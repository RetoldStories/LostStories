"""Tests for the fixed user ([login] fixed_user), its seed and pages from the store.

Uses a tiny made-up master folder, not the game's master lists.
Standard library only: hatch run python -m unittest discover tests
"""

import http.client
import json
import tempfile
import threading
import unittest
from functools import partial
from pathlib import Path

from offline_server import seed
from offline_server.server import Handler, Server
from offline_server.store import FIXED_SNS_USER_ID, Store

MASTER = {
  "cardList": [
    {"cardId": 1, "charaId": 10, "rarity": {}, "hp": 100, "cost": 5},
    {"cardId": 2, "charaId": 10, "rarity": {}, "hp": 90},
    {"cardId": 3, "charaId": 20, "rarity": {}, "defaultCostumeId": 7},
    {"cardId": 4, "charaId": 30},
    {"cardId": 5, "charaId": 40, "rarity": {}},
  ],
  "knightmareFrameList": [{"knightmareFrameId": k} for k in (100, 200, 300)],
  "knightmareFrameCustomizeList": [
    {"knightmareFrameCustomizeId": k * 10 + 1, "knightmareFrameId": k}
    for k in (100, 200, 300)
  ]
  + [
    {"knightmareFrameCustomizeId": 1002, "knightmareFrameId": 100, "sortKey": 9}
  ],
  "backgroundGroupList": [{"backgroundGroupId": 1001}],
  "levelList": [{"id": i, "experience": (i - 1) * 50} for i in range(1, 42)],
}
KINDS = {
  "user": "model",
  "gameUser": "model",
  "userArena": "model",
  "userCardList": "collection",
  "userCardAttributeRankList": "collection",
  "userEmblemList": "collection",
  "userItemList": "collection",
  "userKnightmareFrameCustomizeList": "collection",
  "userTotalChallengeList": "collection",
  "cardList": "collection",
  "eventThing": "model",
}


class Base(unittest.TestCase):
  """A store and a tiny master folder; no tests of its own."""

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    self.master = root / "master"
    self.master.mkdir()
    for name, rows in MASTER.items():
      (self.master / f"{name}.json").write_text(json.dumps(rows))
    self.store = Store(root / "test.sqlite3")
    self.seed = partial(seed.minimal_account, master=self.master)

  def tearDown(self):
    self.store.db.close()
    self.tmp.cleanup()


class FixedUserTest(Base):
  def test_fixed_user_is_created_once_and_seeded(self):
    user = self.store.fixed_user(self.seed)
    self.assertEqual(user["snsUserId"], FIXED_SNS_USER_ID)
    self.assertIsNone(user["tutorialId"])
    self.assertEqual(self.store.fixed_user(self.seed)["id"], user["id"])
    cards = self.store.load_rows(FIXED_SNS_USER_ID, "userCardList")
    # One card per character, only cards with a rarity: 1, 3, 5.
    self.assertEqual([c["cardId"] for c in cards], [1, 3, 5])
    self.assertEqual((cards[0]["hp"], cards[0]["cost"]), (100, 5))
    game_user = self.store.load_object(FIXED_SNS_USER_ID, "gameUser")
    self.assertEqual(game_user["userId"], user["id"])
    self.assertEqual(game_user["myPageCardId"], 1)
    self.assertEqual(game_user["favoriteUserCardId"], cards[0]["userCardId"])
    # Rank 20 (seed.RANK) opens training room 2; the fixture adds 50 a rank.
    self.assertEqual(game_user["rank"], seed.RANK)
    self.assertEqual(game_user["totalExpForNextLevel"], seed.RANK * 50)
    deck = self.store.load_rows(FIXED_SNS_USER_ID, "userDeckList")[0]
    self.assertEqual(deck["userCardId1"], cards[0]["userCardId"])
    parts = self.store.load_rows(
      FIXED_SNS_USER_ID, "userKnightmareFrameCustomizeList"
    )
    self.assertEqual(
      game_user["homeUserKnightmareFrameCustomizeId1"],
      parts[0]["userKnightmareFrameCustomizeId"],
    )
    costumes = self.store.load_rows(FIXED_SNS_USER_ID, "userCostumeList")
    self.assertEqual([c["costumeId"] for c in costumes], [7])
    statuses = self.store.load_rows(FIXED_SNS_USER_ID, "userStatusList")
    self.assertEqual(len(statuses), len(seed.STATUSES))
    self.assertIsNotNone(self.store.load_object(FIXED_SNS_USER_ID, "userArena"))

  def test_delete_account(self):
    self.store.fixed_user(self.seed)
    self.store.delete_account(FIXED_SNS_USER_ID)
    self.assertIsNone(self.store.find_user(FIXED_SNS_USER_ID))
    self.assertEqual(
      self.store.load_rows(FIXED_SNS_USER_ID, "userCardList"), []
    )


class PageTest(Base):
  """Pages over HTTP on 127.0.0.1."""

  def start(self, fixed_user):
    self.server = Server(("127.0.0.1", 0), Handler)
    self.server.store = self.store
    self.server.master = self.master
    self.server.kinds = KINDS
    self.server.fixed_user = fixed_user
    self.server.seed = self.seed
    self.thread = threading.Thread(target=self.server.serve_forever)
    self.thread.start()

  def tearDown(self):
    self.server.shutdown()
    self.server.server_close()
    self.thread.join()
    super().tearDown()

  def page(self, name, ids, sns=None):
    conn = http.client.HTTPConnection(*self.server.server_address)
    headers = {"X-User-Identity": sns} if sns else {}
    conn.request(
      "GET", f"/api/page/{name}?value={','.join(ids)}", None, headers
    )
    data = json.loads(conn.getresponse().read())
    conn.close()
    return data

  def test_menu_with_the_fixed_user(self):
    self.start(fixed_user=True)
    data = self.page(
      "MyPage",
      ["cardList", "userArena", "userCardList", "userTotalChallengeList"],
    )
    self.assertEqual(len(data["cardList"]), len(MASTER["cardList"]))
    self.assertEqual(len(data["userCardList"]), 3)
    self.assertEqual(data["userTotalChallengeList"], [])
    self.assertIn("userArenaId", data["userArena"])
    # Not requested, but the real menu page carries it.
    self.assertEqual(data["gameUser"]["myPageCardId"], 1)
    self.assertEqual(data["presentCount"], 0)
    # Present, even empty, it would open the login bonus popup.
    self.assertNotIn("loginBonusList", data)

  def test_profile_with_the_fixed_user(self):
    # The profile template reads both without checks (blank page otherwise).
    self.start(fixed_user=True)
    data = self.page(
      "MyProfileTop",
      ["gameUser", "userEmblemList", "userCardAttributeRankList"],
    )
    self.assertEqual(data["gameUser"]["emblemId"], seed.EMBLEM)
    self.assertEqual(data["userEmblemList"][0]["emblemId"], seed.EMBLEM)
    ranks = data["userCardAttributeRankList"]
    self.assertEqual(
      sorted(r["attribute"] for r in ranks), sorted(seed.ATTRIBUTES)
    )
    self.assertTrue(all(r["level"] == 1 for r in ranks))

  def test_every_kmf_owns_all_its_parts(self):
    # The client drops a KMF's weapon list when a master part is missing.
    self.start(fixed_user=True)
    parts = self.page("MyPage", ["userKnightmareFrameCustomizeList"])[
      "userKnightmareFrameCustomizeList"
    ]
    owned = sorted(p["knightmareFrameCustomizeId"] for p in parts)
    wanted = [
      p["knightmareFrameCustomizeId"]
      for p in MASTER["knightmareFrameCustomizeList"]
    ]
    self.assertEqual(owned, sorted(wanted))
    selected = [p["knightmareFrameCustomizeId"] for p in parts if p["selected"]]
    self.assertEqual(sorted(selected), [1001, 2001, 3001])

  def test_fixed_user_ignores_the_client_id(self):
    self.start(fixed_user=True)
    data = self.page("TopPage", ["user", "gameUser"], sns="someone-else")
    self.assertEqual(data["user"]["snsUserId"], FIXED_SNS_USER_ID)
    self.assertIn("gameUser", data)
    self.assertEqual(data["eventList"], [])

  def test_new_client_without_fixed_user(self):
    self.start(fixed_user=False)
    data = self.page("TopPage", ["user", "gameUser", "userItemList"])
    self.assertNotIn("user", data)
    self.assertNotIn("gameUser", data)
    self.assertEqual(data["userItemList"], [])

  def test_created_account_without_game_user(self):
    self.start(fixed_user=False)
    user = self.store.create_user(viewer_id="1")
    data = self.page(
      "MyPage", ["user", "userCardList", "eventThing"], sns=user["snsUserId"]
    )
    self.assertEqual(data["user"]["id"], user["id"])
    self.assertNotIn("gameUser", data)
    self.assertEqual(data["userCardList"], [])
    self.assertEqual(data["eventThing"], {})


if __name__ == "__main__":
  unittest.main()
