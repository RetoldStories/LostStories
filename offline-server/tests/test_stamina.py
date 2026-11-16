"""Tests for stamina (stamina.py): the time refill, pizza and Sakuradite.

Standard library only: hatch run python -m unittest discover tests
"""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from offline_server import actions, server, stamina
from offline_server.actions import Action
from offline_server.store import Store
from offline_server.wire import Json

START = datetime.fromisoformat("2026-11-16T12:00:00.000000+00:00")


def status(status_id: str, point: int, checked: datetime) -> Json:
  return {
    "statusId": status_id,
    "point": point,
    "checkPeriod": 6 if status_id == "ACP" else 0,
    "periodicPoint": 1 if status_id == "ACP" else 0,
    "checkedAt": checked.isoformat(timespec="microseconds"),
    "createdAt": "then",
  }


class StaminaTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "test.sqlite3")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.fill(acp=40, items={"CURE_AP_50": 3, "PRESENTED_MONEY": 150})

  def tearDown(self) -> None:
    self.store.db.close()
    self.tmp.cleanup()

  def fill(
    self,
    acp: int,
    items: dict[str, int],
    game_user: Json | None = None,
    checked: datetime | None = None,
  ) -> None:
    # The actions refill up to now, so by default no time has passed.
    at = checked or datetime.fromisoformat(actions.now())

    def go(act: Action) -> None:
      act.put("userStatusList", status("ACP", acp, at))
      act.put("userStatusList", status("MAX_ACP", 100, at))
      for item_id, num in items.items():
        act.put("userItemList", {"itemId": item_id, "quantity": num})
      act.set("gameUser", game_user or {"useMoneyDailyApCureCount": 0})

    actions.apply(self.store, self.user, go)

  def run_action(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def row(self, model: str, key: str) -> Json:
    rows = self.store.load_rows(self.user["snsUserId"], model)
    return next(r for r in rows if r[actions.KEYS[model]] == key)

  def refresh_at(self, minutes: float) -> None:
    self.fill(acp=40, items={}, checked=START)

    def go(act: Action) -> None:
      stamina.refresh(act, START + timedelta(minutes=minutes))

    actions.apply(self.store, self.user, go)

  def test_registered_by_the_server(self) -> None:
    self.assertIn(stamina, server.ACTION_MODULES)

  def test_one_point_every_six_minutes(self) -> None:
    self.refresh_at(20)  # three steps, 2 minutes into the fourth
    acp = self.row("userStatusList", "ACP")
    self.assertEqual(acp["point"], 43)
    # checkedAt stays on the last step, so the client's countdown agrees.
    self.assertEqual(
      datetime.fromisoformat(acp["checkedAt"]), START + timedelta(minutes=18)
    )

  def test_refill_stops_at_the_maximum(self) -> None:
    self.refresh_at(6 * 200)
    self.assertEqual(self.row("userStatusList", "ACP")["point"], 100)

  def test_pizza_refills_and_may_pass_the_maximum(self) -> None:
    answer = self.run_action("item/use", {"itemId": "CURE_AP_50", "num": 2})
    self.assertEqual(self.row("userStatusList", "ACP")["point"], 140)
    self.assertEqual(self.row("userItemList", "CURE_AP_50")["quantity"], 1)
    self.assertEqual(
      sorted(answer), ["userItemList", "userStatusList"]
    )  # as captured

  def test_refusals(self) -> None:
    refused = [
      ("item/use", {"itemId": "CURE_AP_50", "num": 4}),  # only 3
      ("item/use", {"itemId": "GOLD", "num": 1}),  # not a stamina item
      ("item/use", {"itemId": "CURE_AP_50", "num": 0}),
    ]
    for name, body in refused:
      with self.assertRaises(actions.ActionError, msg=body):
        self.run_action(name, body)
    self.fill(acp=100, items={})
    for name, body in (
      ("item/use", {"itemId": "CURE_AP_50", "num": 1}),
      ("money/use", {"num": 1}),
    ):
      with self.assertRaises(actions.ActionError, msg=name):  # full
        self.run_action(name, body)

  def test_sakuradite_refills_fully_but_at_least_100(self) -> None:
    answer = self.run_action("money/use", {"num": 1})
    self.assertEqual(self.row("userStatusList", "ACP")["point"], 140)
    self.assertEqual(
      self.row("userItemList", "PRESENTED_MONEY")["quantity"], 50
    )
    self.assertEqual(answer["gameUser"]["useMoneyDailyApCureCount"], 1)
    self.fill(acp=10, items={"PRESENTED_MONEY": 100})
    self.run_action("money/use", {"num": 1})  # 90 missing: still 100
    self.assertEqual(self.row("userStatusList", "ACP")["point"], 110)
    with self.assertRaises(actions.ActionError):  # no Sakuradite left
      self.run_action("money/use", {"num": 1})

  def test_thirty_sakuradite_refills_a_day(self) -> None:
    today = actions.now()
    self.fill(
      acp=0,
      items={"PRESENTED_MONEY": 1000},
      game_user={
        "useMoneyDailyApCureCount": 30,
        "useMoneyDailyApCureAt": today,
      },
    )
    with self.assertRaises(actions.ActionError):
      self.run_action("money/use", {"num": 1})
    yesterday = (stamina.today_start() - timedelta(hours=1)).isoformat()
    self.fill(
      acp=0,
      items={"PRESENTED_MONEY": 1000},
      game_user={
        "useMoneyDailyApCureCount": 30,
        "useMoneyDailyApCureAt": yesterday,
      },
    )
    answer = self.run_action("money/use", {"num": 1})
    self.assertEqual(answer["gameUser"]["useMoneyDailyApCureCount"], 1)


if __name__ == "__main__":
  unittest.main()
