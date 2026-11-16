"""Tests for the action helper (actions.py) and its route in the server.

Standard library only: hatch run python -m unittest discover tests
"""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from offline_server import actions
from offline_server.actions import Action, Handler
from offline_server.server import Handler as RequestHandler
from offline_server.server import Server, Site
from offline_server.store import Store
from offline_server.wire import Body, Json, as_json


class ActionTest(unittest.TestCase):
  """Registers its own test actions and removes them again."""

  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "test.sqlite3")
    self.user = self.store.create_user(viewer_id="1")
    self.sns = self.user["snsUserId"]
    self.names: list[str] = []

  def tearDown(self) -> None:
    for name in self.names:
      actions.HANDLERS.pop(name, None)
    self.store.db.close()
    self.tmp.cleanup()

  def register(self, name: str, handler: Handler) -> None:
    self.names.append(name)
    actions.action(name)(handler)

  def run_action(self, name: str, body: Json | None = None) -> Json:
    return actions.run(self.store, name, self.sns, body or {})


class HelperTest(ActionTest):
  def stored_user(self) -> Json:
    user = self.store.find_user(self.sns)
    assert user is not None
    return user

  def test_answer_has_only_changed_rows(self) -> None:
    def handler(act: Action, body: Body) -> None:
      act.put("userItemList", {"itemId": 1, "num": as_json(body)["num"]})
      act.put("userItemList", {"itemId": 2, "num": 5})

    self.register("test/items", handler)
    answer = self.run_action("test/items", {"num": 3})
    self.assertEqual(
      answer,
      {"userItemList": [{"itemId": 1, "num": 3}, {"itemId": 2, "num": 5}]},
    )

  def test_rows_are_stored_and_merged_by_key(self) -> None:
    self.register(
      "test/put",
      lambda act, body: act.put("userItemList", as_json(body)["row"]),
    )
    self.run_action("test/put", {"row": {"itemId": 1, "num": 3}})
    self.run_action("test/put", {"row": {"itemId": 2, "num": 1}})
    self.run_action("test/put", {"row": {"itemId": 1, "num": 7}})
    self.assertEqual(
      self.store.load_rows(self.sns, "userItemList"),
      [{"itemId": 1, "num": 7}, {"itemId": 2, "num": 1}],
    )

  def test_reads_see_the_actions_own_changes(self) -> None:
    seen: Json = {}

    def handler(act: Action, body: Body) -> None:
      act.put("userItemList", {"itemId": 1, "num": 1})
      seen["rows"] = act.list("userItemList")
      seen["found"] = act.find("userItemList", 1)

    self.register("test/read", handler)
    self.run_action("test/read")
    self.assertEqual(seen["rows"], [{"itemId": 1, "num": 1}])
    self.assertEqual(seen["found"], {"itemId": 1, "num": 1})

  def test_delete_answers_keys_with_their_type(self) -> None:
    self.register(
      "test/put",
      lambda act, body: act.put("userDeckList", as_json(body)["row"]),
    )
    self.register(
      "test/delete", lambda act, body: act.delete("userDeckList", "MAIN1")
    )
    self.run_action("test/put", {"row": {"deckType": "MAIN1", "name": "a"}})
    answer = self.run_action("test/delete")
    self.assertEqual(answer, {"deleted": {"userDeckList": ["MAIN1"]}})
    self.assertEqual(self.store.load_rows(self.sns, "userDeckList"), [])

  def test_object_models(self) -> None:
    def handler(act: Action, body: Body) -> None:
      act.update("user", tutorialId="TU0100")
      act.set(
        "gameUser", {"userId": (act.get("user") or {})["id"], "name": "a"}
      )

    self.register("test/objects", handler)
    answer = self.run_action("test/objects")
    self.assertEqual(answer["user"]["tutorialId"], "TU0100")
    self.assertEqual(answer["user"]["id"], self.user["id"])
    self.assertEqual(answer["gameUser"]["name"], "a")
    self.assertEqual(self.stored_user()["tutorialId"], "TU0100")
    self.assertEqual(
      (self.store.load_object(self.sns, "gameUser") or {})["name"], "a"
    )

  def test_extra_fields(self) -> None:
    def handler(act: Action, body: Body) -> None:
      act.extra["battle"] = {"questData": {}}

    self.register("test/extra", handler)
    self.assertEqual(
      self.run_action("test/extra"), {"battle": {"questData": {}}}
    )

  def test_failing_handler_changes_nothing(self) -> None:
    def handler(act: Action, body: Body) -> None:
      act.put("userItemList", {"itemId": 1, "num": 1})
      act.update("user", tutorialId="TU0100")
      raise actions.ActionError("title", "text")

    self.register("test/fail", handler)
    with self.assertRaises(actions.ActionError):
      self.run_action("test/fail")
    self.assertEqual(self.store.load_rows(self.sns, "userItemList"), [])
    self.assertEqual(self.stored_user()["tutorialId"], "OP0000")

  def test_unknown_account(self) -> None:
    self.register("test/noop", lambda act, body: None)
    with self.assertRaises(actions.ActionError):
      actions.run(self.store, "test/noop", "no-such-id", {})

  def test_misuse_fails_early(self) -> None:
    def wrong_kind(act: Action, body: Body) -> None:
      act.set("userItemList", {})

    def no_key(act: Action, body: Body) -> None:
      act.put("userItemList", {"num": 1})

    self.register("test/kind", wrong_kind)
    self.register("test/key", no_key)
    with self.assertRaises(ValueError):
      self.run_action("test/kind")
    with self.assertRaises(KeyError):
      self.run_action("test/key")


class RouteTest(ActionTest):
  """The route in the server, over HTTP on 127.0.0.1."""

  def setUp(self) -> None:
    super().setUp()
    self.server = Server(("127.0.0.1", 0), RequestHandler)
    self.server.site = Site(
      web_roots=[],
      master=Path(self.tmp.name),
      kinds={},
      addressables=None,
      filelist=None,
      raw_data=None,
      store=self.store,
      fixed_user=False,
      seed=lambda user: ({}, {}),
    )
    self.thread = threading.Thread(target=self.server.serve_forever)
    self.thread.start()

  def tearDown(self) -> None:
    self.server.shutdown()
    self.server.server_close()
    self.thread.join()
    super().tearDown()

  def post(
    self, path: str, body: Json, sns: str | None = None
  ) -> tuple[int, Json]:
    conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
    headers = {"Content-Type": "application/JSON"}
    if sns:
      headers["X-User-Identity"] = sns
    conn.request("POST", path, json.dumps(body), headers)
    response = conn.getresponse()
    data: Json = json.loads(response.read())
    conn.close()
    return response.status, data

  def test_success_answer(self) -> None:
    self.register(
      "test/route",
      lambda act, body: act.put("userItemList", as_json(body)["row"]),
    )
    status, data = self.post(
      "/api/test/route", {"row": {"itemId": 9, "num": 1}}, self.sns
    )
    self.assertEqual(status, 200)
    self.assertEqual(list(data)[:2], ["resultCode", "currentTime"])
    self.assertEqual(data["resultCode"], "success")
    self.assertEqual(data["userItemList"], [{"itemId": 9, "num": 1}])

  def test_error_answer(self) -> None:
    def handler(act: Action, body: Body) -> None:
      raise actions.ActionError("タイトル", "本文")

    self.register("test/refuse", handler)
    status, data = self.post("/api/test/refuse", {}, self.sns)
    self.assertEqual(status, actions.ERROR_STATUS)
    self.assertEqual(data["resultCode"], "error")
    self.assertEqual((data["title"], data["errorTxt"]), ("タイトル", "本文"))

  def test_missing_account_is_an_error(self) -> None:
    self.register("test/noop", lambda act, body: None)
    status, data = self.post("/api/test/noop", {})
    self.assertEqual(status, actions.ERROR_STATUS)
    self.assertEqual(data["resultCode"], "error")


class MoneyTest(ActionTest):
  def test_money_init_lists_no_products(self) -> None:
    # Registered by the server itself (its import of money), not by a test.
    self.assertTrue(actions.known("money/init"))
    answer = self.run_action("money/init")
    self.assertEqual(answer, {"commonMoneyInitInfo": []})


if __name__ == "__main__":
  unittest.main()
