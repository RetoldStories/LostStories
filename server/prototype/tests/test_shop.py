"""Tests for the shop (shop.py): the page, buying, limits, resets, where the
rewards go, and a replay of the captured purchases.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from offline_server import actions, gacha, shop
from offline_server.actions import Action, ActionError
from offline_server.store import Store
from offline_server.wire import Json

# A Thursday: this week ends on Sunday 2026-12-06.
THURSDAY = "2026-12-03T05:11:00+09:00"
NEXT_WEEK = "2026-12-07T10:00:00+09:00"


def item(item_id: int, kind: str, generic: object, **fields: object) -> Json:
  return {
    "id": item_id,
    "shopId": 1,
    "shopItemType": kind,
    "genericId": generic,
    "num": 1,
    "consumeType": "ITEM",
    "needItemId": "MEDAL",
    "needNumber": 10,
    "limitedNumber": 3,
    "noResetFlag": False,
    **fields,
  }


SHOPS: list[Json] = [
  {
    "shopId": 1,
    "shopType": "ITEM",
    "resetType": "WEEKLY",
    "shopItemList": [
      item(101, "ITEM", "POTION", num=2),
      item(102, "CARD", 101, needNumber=50, limitedNumber=1),
      item(103, "ITEM", "COSTUME_1010", needNumber=40, limitedNumber=1),
      item(
        104,
        "SET",
        None,
        rewardCode="ITEM_POTION_5,ITEM_ELIXIR_1",
        needNumber=30,
        limitedNumber=7,
      ),
      item(
        105,
        "ITEM",
        "BGM_1001",
        consumeType="PURCHASED_MONEY",
        needItemId=None,
        needNumber=120,
        limitedNumber=1,
      ),
      item(106, "ITEM", "POTION", openConditionGroupList=["league rank A"]),
      item(107, "SET", "SKIP_QUEST"),
    ],
  },
  {
    "shopId": 2,
    "shopType": "EVENT",
    "resetType": "NONE",
    "schedule": {
      "startDate": "2026-10-22T15:05:00+09:00",
      "closeDate": "2026-11-19T23:59:59+09:00",
    },
    "shopItemList": [item(201, "ITEM", "POTION", shopId=2)],
  },
]
MASTER: dict[str, list[Json]] = {
  "cardList": [
    {
      "cardId": 101,
      "charaId": 1,
      "name": "card 101",
      "rarity": {"rarity": "RARE_2", "rarityNum": 2},
    }
  ],
  "charaList": [{"charaId": 1, "fullName": "chara 1", "enFullName": "Chara 1"}],
  "gachaScheduleList": [],
  "gachaExchangeList": [],
  "itemList": [{"itemId": "MEDAL", "name": "medal"}],
  "knightmareFrameList": [],
  "knightmareFrameCustomizeList": [],
  "shopList": SHOPS,
}


class ShopTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    (root / "master").mkdir()
    for name, rows in MASTER.items():
      (root / "master" / f"{name}.json").write_text(json.dumps(rows))
    gacha.configure(root / "master")
    shop.configure(root / "master")
    self.store = Store(root / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

    def fill(act: Action) -> None:
      act.put("userItemList", {"itemId": "MEDAL", "quantity": 1000})
      act.put("userItemList", {"itemId": "MONEY", "quantity": 500})

    actions.apply(self.store, self.user, fill)
    patcher = mock.patch.object(shop, "now", return_value=THURSDAY)
    patcher.start()
    self.addCleanup(patcher.stop)

  def tearDown(self) -> None:
    gacha.DATA = None
    shop.SHOPS = []
    self.tmp.cleanup()

  def buy(self, item_id: int, num: int = 1, shop_id: int = 1) -> Json:
    return actions.run(
      self.store,
      "shop/buy",
      self.user["snsUserId"],
      {"shopId": shop_id, "shopItemId": item_id, "num": num},
    )

  def rows(self, model: str) -> dict[Any, Json]:
    return {
      r[actions.KEYS[model]]: r
      for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def test_page_has_open_shops_resets_and_one_row_per_item(self) -> None:
    fields = shop.page_fields("ShopTop")
    self.assertEqual([s["shopId"] for s in fields["shopList"]], [1])
    self.assertEqual(fields["weeklyShopResetAt"], "2026-12-06T23:59:59+09:00")
    self.assertEqual(fields["monthlyShopResetAt"], "2026-12-31T23:59:59+09:00")
    self.assertEqual(shop.page_fields("MyPage"), {})
    actions.apply(self.store, self.user, shop.refresh)
    rows = self.rows("userShopItemList")
    self.assertEqual(sorted(rows), [101, 102, 103, 104, 105, 106, 107])
    self.assertEqual(
      [r["opened"] for _, r in sorted(rows.items())],
      [True, True, True, True, True, False, True],
    )

  def test_buying_pays_adds_the_item_and_counts(self) -> None:
    answer = self.buy(101, num=2)
    items = {r["itemId"]: r["quantity"] for r in answer["userItemList"]}
    # 2 purchases cost 20 medals and give 2 × 2 potions.
    self.assertEqual(items, {"MEDAL": 980, "POTION": 4})
    self.assertEqual(answer["userShopItemList"][0]["num"], 2)
    self.assertEqual(self.buy(101)["userShopItemList"][0]["num"], 3)

  def test_a_set_gives_every_reward_once_per_purchase(self) -> None:
    answer = self.buy(104, num=2)
    items = {r["itemId"]: r["quantity"] for r in answer["userItemList"]}
    self.assertEqual(items, {"MEDAL": 940, "POTION": 10, "ELIXIR": 2})

  def test_pilots_and_costumes_go_into_the_present_box(self) -> None:
    answer = self.buy(102)
    self.assertEqual([r["itemId"] for r in answer["userItemList"]], ["MEDAL"])
    self.buy(103)
    presents = self.store.load_rows(self.user["snsUserId"], "presentList")
    self.assertEqual(
      sorted(
        (p["presentType"], p.get("cardId") or p["itemId"]) for p in presents
      ),
      [("CARD", 101), ("ITEM", "COSTUME_1010")],
    )
    # Receiving the costume makes it the account's, with no item row.
    ids = [p["id"] for p in presents]
    actions.run(
      self.store, "present/receive", self.user["snsUserId"], {"presentIds": ids}
    )
    self.assertIn(1010, self.rows("userCostumeList"))
    self.assertNotIn("COSTUME_1010", self.rows("userItemList"))
    self.assertIn(
      101,
      {
        c["cardId"]
        for c in self.store.load_rows(self.user["snsUserId"], "userCardList")
      },
    )

  def test_bgm_is_an_item_paid_with_paid_sakuradite_only(self) -> None:
    def set_money(act: Action) -> None:
      # Free Sakuradite does not count: only MONEY pays this item.
      act.put("userItemList", {"itemId": "MONEY", "quantity": 100})
      act.put("userItemList", {"itemId": "PRESENTED_MONEY", "quantity": 9999})

    actions.apply(self.store, self.user, set_money)
    with self.assertRaises(ActionError):
      self.buy(105)
    self.assertEqual(self.rows("userItemList")["MONEY"]["quantity"], 100)

    def more(act: Action) -> None:
      act.put("userItemList", {"itemId": "MONEY", "quantity": 600})

    actions.apply(self.store, self.user, more)
    answer = self.buy(105)
    items = {r["itemId"]: r["quantity"] for r in answer["userItemList"]}
    self.assertEqual(items, {"MONEY": 480, "BGM_1001": 1})

  def test_refused_purchases_change_nothing(self) -> None:
    self.buy(102)  # limit 1
    cases = [
      (102, 1, 1),  # limit reached
      (101, 4, 1),  # 4 over a limit of 3
      (106, 1, 1),  # condition not met
      (107, 1, 1),  # a set without reward codes
      (101, 0, 1),  # nothing
      (999, 1, 1),  # no such item
      (201, 1, 2),  # a shop that closed
    ]
    for item_id, num, shop_id in cases:
      with self.subTest(item=item_id), self.assertRaises(ActionError):
        self.buy(item_id, num, shop_id)
    self.assertEqual(self.rows("userItemList")["MEDAL"]["quantity"], 950)
    self.assertEqual(self.rows("userShopItemList")[102]["num"], 1)

  def test_not_enough_currency_changes_nothing(self) -> None:
    def poor(act: Action) -> None:
      act.put("userItemList", {"itemId": "MEDAL", "quantity": 9})

    actions.apply(self.store, self.user, poor)
    with self.assertRaises(ActionError):
      self.buy(101)
    self.assertEqual(self.rows("userItemList")["MEDAL"]["quantity"], 9)

  def test_a_weekly_count_starts_again_in_the_next_week(self) -> None:
    self.buy(101, num=3)
    with mock.patch.object(shop, "now", return_value=NEXT_WEEK):
      answer = self.buy(101, num=2)
    self.assertEqual(answer["userShopItemList"][0]["num"], 2)


@unittest.skipUnless(
  (Path(__file__).resolve().parents[4] / "data/sources/captures/shop").is_dir(),
  "no captured shop purchases on this PC",
)
class ShopCaptureTest(unittest.TestCase):
  """The 36 purchases of the capture of 2026-12-02 (shops 1118, 6 and 4)
  against an account seeded from it: the same rows come back."""

  DATA = Path(__file__).resolve().parents[4] / "data"

  def load(self, name: str) -> Json:
    path = self.DATA / "sources" / "captures" / "shop" / name
    return json.loads(path.read_text(encoding="utf-8"))

  def test_replay_of_the_captured_purchases(self) -> None:
    master = self.DATA / "build" / "webapp" / "master"
    with tempfile.TemporaryDirectory() as tmp:
      gacha.configure(master)
      shop.configure(master)
      store = Store(Path(tmp))
      user = store.create_user(viewer_id="1", tutorial_id=None)
      try:
        self.replay(store, user)
      finally:
        gacha.DATA = None
        shop.SHOPS = []

  def replay(self, store: Store, user: Json) -> None:
    top = self.load("01_page_ShopTop.response.json")
    by_id = {i["id"]: i for s in shop.SHOPS for i in s["shopItemList"]}
    calls = sorted(
      p.name[:2]
      for p in (self.DATA / "sources" / "captures" / "shop").glob("*_shop_buy.request.json")
    )
    seeded: dict[str, int] = {}

    def seed_items(act: Action) -> None:
      for number in calls:
        request = self.load(f"{number}_shop_buy.request.json")
        answer = self.load(f"{number}_shop_buy.response.json")
        entry = by_id[request["shopItemId"]]
        if entry["shopItemType"] == "SET" and not entry.get("rewardCode"):
          continue
        delta = {entry["needItemId"]: -entry["needNumber"] * request["num"]}
        for code in shop.reward_codes(entry):
          if code.startswith("ITEM_"):
            name, _, amount = code[5:].rpartition("_")
            delta[name] = delta.get(name, 0) + int(amount) * request["num"]
        for row in answer["userItemList"]:
          name = row["itemId"]
          if name not in seeded and name in delta:
            # What the account held before its first appearance here.
            seeded[name] = row["quantity"] - delta[name]
            act.put("userItemList", {**row, "quantity": seeded[name]})

    actions.apply(store, user, seed_items)

    def seed_rows(act: Action) -> None:
      for row in top["userShopItemList"]:
        act.put("userShopItemList", row)

    actions.apply(store, user, seed_rows)
    for number in calls:
      request = self.load(f"{number}_shop_buy.request.json")
      expected = self.load(f"{number}_shop_buy.response.json")
      # The capture's clock, cut to microseconds.
      at = re.sub(r"(\.\d{6})\d+", r"\1", expected["currentTime"])
      with (
        self.subTest(call=number),
        mock.patch.object(shop, "now", return_value=at),
      ):
        entry = by_id[request["shopItemId"]]
        if entry["shopItemType"] == "SET" and not entry.get("rewardCode"):
          with self.assertRaises(ActionError):
            actions.run(store, "shop/buy", user["snsUserId"], request)
          continue
        answer = actions.run(store, "shop/buy", user["snsUserId"], request)
        self.assertEqual(
          {r["itemId"]: r["quantity"] for r in answer["userItemList"]},
          {r["itemId"]: r["quantity"] for r in expected["userItemList"]},
        )
        self.assertEqual(
          [(r["shopItemId"], r["num"]) for r in answer["userShopItemList"]],
          [(r["shopItemId"], r["num"]) for r in expected["userShopItemList"]],
        )


if __name__ == "__main__":
  unittest.main()
