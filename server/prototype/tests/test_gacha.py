"""Tests for the gacha (gacha.py): paying, drawing, new cards, duplicates.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import random
import tempfile
import unittest
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any
from unittest import mock

from offline_server import actions, gacha, presents, rules
from offline_server.actions import Action
from offline_server.store import Store
from offline_server.wire import Json


def card(card_id: int, chara: int, stars: int) -> Json:
  return {
    "cardId": card_id,
    "charaId": chara,
    "name": f"card {card_id}",
    "attribute": "KNIGHT",
    "defaultCostumeId": chara * 10,
    "rarity": {"rarity": f"RARE_{stars}", "rarityNum": stars},
    "hp": 100 * stars,
  }


SELECTABLE: Json = {
  "id": 1795,
  "gachaType": "SELECTABLE",
  "gachaGroupId": 129,
  "gachaGroup": {"id": 129, "types": "SELECT_BY_VALUE", "value": 2},
  "selectableCardList": [{"id": 401}, {"id": 402}, {"id": 403}],
  "gachaKindList": [
    {
      "gachaKindId": 3346,
      "beanKind": "SELECTABLE",
      "needPointKind": "MONEY",
      "needQuantity": 300,
    },
    {
      "gachaKindId": 3347,
      "beanKind": "SELECTABLE10",
      "needPointKind": "MONEY",
      "needQuantity": 3000,
    },
  ],
}
TICKET: Json = {
  "id": 1004,
  "gachaType": "RARE",
  "gachaKindList": [
    {
      "gachaKindId": 1006,
      "beanKind": "RARE",
      "needPointKind": "ITEM",
      "needQuantity": 1,
      "itemId": "GACHA_RANK_4_TICKET",
    },
  ],
}
PICKUP: Json = {
  "id": 1900,
  "gachaType": "PICKUP",
  "bonusCardIdList": [499],
  "gachaKindList": [
    {
      "gachaKindId": 1901,
      "beanKind": "RARE10",
      "needPointKind": "MONEY",
      "needQuantity": 3000,
    },
  ],
}
STANDARD: Json = {
  "id": 1001,
  "gachaType": "RARE",
  "gachaKindList": [
    {
      "gachaKindId": 1001,
      "beanKind": "RARE",
      "needPointKind": "MONEY",
      "needQuantity": 300,
    },
    {
      "gachaKindId": 1002,
      "beanKind": "RARE10",
      "needPointKind": "MONEY",
      "needQuantity": 3000,
    },
  ],
}
# The free event 10-pull of the capture of 2026-11-17: one pull a day.
EVENT: Json = {
  "id": 1804,
  "gachaType": "RARE",
  "gachaKindList": [
    {
      "gachaKindId": 3365,
      "beanKind": "RARE10",
      "needPointKind": "FREE",
      "needQuantity": 0,
      "type": "STOCK",
      "times": 20,
      "startAt": "2026-11-12T15:05:00+09:00",
      "endAt": "2026-12-07T15:05:00+09:00",
    },
  ],
}
MASTER: dict[str, list[Json]] = {
  "cardList": [card(101, 1, 1), card(201, 2, 2), card(301, 3, 3)]
  + [card(400 + i, 4 + i, 4) for i in (1, 2, 3)]
  + [card(499, 7, 4)],
  "charaList": [
    {"charaId": c, "fullName": f"chara {c}", "enFullName": f"Chara {c}"}
    for c in range(1, 8)
  ],
  "gachaScheduleList": [SELECTABLE, TICKET, PICKUP, STANDARD, EVENT],
  # Points are only added on banners with offers.
  "gachaExchangeList": [
    {"gachaExchangeId": 1, "gachaScheduleIds": "1795", "needGachaPoint": 100},
    {"gachaExchangeId": 2, "gachaScheduleIds": "1001", "needGachaPoint": 100},
  ],
  "itemList": [
    {"itemId": "GACHA_RANK_4_TICKET", "name": "★4確定スカウトチケット"}
  ],
  "knightmareFrameList": [
    {"knightmareFrameId": 50, "name": "KMF 50", "enName": "Kmf 50"}
  ],
  "knightmareFrameCustomizeList": [
    {
      "knightmareFrameCustomizeId": 5002,
      "knightmareFrameId": 50,
      "sortKey": 2,
      "fieldId": 7,
      "field": {"fieldId": 7, "fieldTypeNo": 12},
    },
    {
      "knightmareFrameCustomizeId": 5001,
      "knightmareFrameId": 50,
      "sortKey": 1,
      "fieldId": 6,
      "field": {"fieldId": 6, "fieldTypeNo": 10},
    },
  ],
}


DAY_17 = "2026-11-17T04:50:59+09:00"


class GachaTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    (root / "master").mkdir()
    for name, rows in MASTER.items():
      (root / "master" / f"{name}.json").write_text(json.dumps(rows))
    gacha.configure(root / "master")
    self.store = Store(root / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

    def fill(act: Action) -> None:
      act.put("userCardList", {"userCardId": "own", "cardId": 101, "level": 1})
      for item_id, num in (
        ("PRESENTED_MONEY", 2000),
        ("EXTRA_MONEY", 1500),
        ("MONEY", 5000),
      ):
        act.put("userItemList", {"itemId": item_id, "quantity": num})

    actions.apply(self.store, self.user, fill)

  def tearDown(self) -> None:
    gacha.DATA = None
    self.tmp.cleanup()

  def run_action(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def draw(self, schedule: int, bean: str, seed: int = 1) -> Json:
    answers: list[Json] = []

    def go(act: Action) -> None:
      gacha.draw(
        act,
        {"gachaScheduleId": schedule, "gachaBeanKind": bean},
        rng=random.Random(seed),
      )
      answers.append(act.answer())

    actions.apply(self.store, self.user, go)
    return answers[0]

  def rows(self, model: str) -> dict[Any, Json]:
    return {
      r[actions.KEYS[model]]: r
      for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def pulls(self, count: int) -> list[Json]:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    return [self.draw(1795, "SELECTABLE", seed=n) for n in range(count)]

  def stored_history(self) -> list[Json]:
    return self.store.load_rows(self.user["snsUserId"], "gachaHistoryList")

  def test_history_lists_pulls_newest_first_and_replays_them(self) -> None:
    answers = self.pulls(3)
    for answer in answers:  # kept, but never answered as a model
      self.assertNotIn("gachaHistoryList", answer)
    page = gacha.page_fields(
      "GachaHistory", partial(self.store.load_rows, self.user["snsUserId"]), {}
    )
    entries = page["gachaHistoryList"]
    self.assertEqual(page["gachaHistoryCount"], 3)
    self.assertEqual(
      [e["id"] for e in entries],
      sorted((e["id"] for e in entries), reverse=True),
    )
    first = entries[0]
    self.assertEqual(first["gachaScheduleId"], 1795)
    self.assertEqual(first["gachaBeanKind"], "SELECTABLE")
    self.assertEqual(
      first["gachaSchedule"]["gachaKindList"], SELECTABLE["gachaKindList"]
    )
    self.assertEqual(
      gacha.LONG_MAX - first["reverseCreatedAt"],
      int(datetime.fromisoformat(first["createdAt"]).timestamp()),
    )
    # The newest entry replays the last pull: same pilots and animation.
    replay = gacha.result(self.stored_history(), first["id"])["gachaAnimation"]
    last = answers[-1]["gachaAnimation"]
    self.assertEqual(replay["effects"], last["effects"])
    self.assertEqual(
      [c["cardId"] for c in replay["cardList"]],
      [c["cardId"] for c in last["cardList"]],
    )

  def test_history_keeps_only_the_newest_pulls(self) -> None:
    with mock.patch.object(gacha, "history_limit", return_value=3):
      self.pulls(5)
    stored = self.stored_history()
    self.assertEqual(len(stored), 3)
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    page = gacha.page_fields(
      "GachaHistory", partial(self.store.load_rows, self.user["snsUserId"]), {}
    )
    self.assertEqual(page["gachaHistoryCount"], 3)

  def test_history_result_of_an_unknown_pull_is_an_error(self) -> None:
    self.pulls(1)
    with self.assertRaises(actions.ActionError):
      gacha.result(self.stored_history(), "NOSUCHPULL")

  def test_history_leaves_out_pulls_of_banners_that_are_gone(self) -> None:
    self.pulls(1)
    row = self.stored_history()[0]
    row["gachaScheduleId"] = 999
    self.assertEqual(gacha.history_entries([row]), [])

  def test_selectable_banner_needs_its_pick_ups(self) -> None:
    with self.assertRaises(actions.ActionError):
      self.run_action(
        "gacha/draw", {"gachaScheduleId": 1795, "gachaBeanKind": "SELECTABLE"}
      )
    with self.assertRaises(actions.ActionError):  # two are needed
      self.run_action(
        "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401]}
      )
    answer = self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    self.assertEqual(answer["userGachaGroupList"][0]["cardIds"], [401, 402])

  def test_ten_pull_pays_free_currency_first_and_counts(self) -> None:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    answer = self.draw(1795, "SELECTABLE10")
    items = self.rows("userItemList")
    # 3000: 2000 presented, then 1000 of the 1500 extra; paid money untouched.
    self.assertEqual(
      (
        items["PRESENTED_MONEY"]["quantity"],
        items["EXTRA_MONEY"]["quantity"],
        items["MONEY"]["quantity"],
      ),
      (0, 500, 5000),
    )
    entries = answer["gachaAnimation"]["cardList"]
    self.assertEqual(len(entries), 10)
    self.assertGreaterEqual(max(e["rarity"] for e in entries), 3)
    pieces = answer["gachaAnimation"]["effects"]["direction2"]
    self.assertEqual(len(pieces), 10)
    for entry, (start, final, chess) in zip(entries, pieces):
      # Final colour = rarity, piece = attribute (KNIGHT is 2).
      self.assertEqual((final, chess), (entry["rarity"], 2))
      self.assertLessEqual(start, final)
    self.assertEqual(self.rows("userGachaPointList")[1795]["point"], 10)
    # An unlimited kind keeps no count, as the real server answered.
    self.assertNotIn(3347, self.rows("userGachaKindList"))

  def test_new_cards_and_duplicates(self) -> None:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    answer = self.draw(1795, "SELECTABLE10", seed=3)
    entries = answer["gachaAnimation"]["cardList"]
    cards = self.rows("userCardList")
    owned = {r["cardId"] for r in cards.values()}
    for e in entries:
      self.assertIn(e["cardId"], owned)
    limit = self.rows("userCardLimitBreakList")
    for card_id in {e["cardId"] for e in entries}:
      copies = sum(1 for e in entries if e["cardId"] == card_id)
      new = 1 if card_id != 101 else 0  # 101 was owned before
      self.assertEqual(
        limit.get(card_id, {}).get("quantity", 0), 15 * (copies - new)
      )
    new_card = next(e for e in entries if e.get("isNew"))
    chara = next(
      c["charaId"]
      for c in MASTER["cardList"]
      if c["cardId"] == new_card["cardId"]
    )
    self.assertIn(chara, self.rows("userCharaList"))
    self.assertIn(chara * 10, self.rows("userCostumeList"))

  def test_not_enough_currency_changes_nothing(self) -> None:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    self.draw(1795, "SELECTABLE10")
    self.draw(1795, "SELECTABLE10")  # 3500 + 5000 - 6000 = 2500 left
    with self.assertRaises(actions.ActionError):
      self.run_action(
        "gacha/draw", {"gachaScheduleId": 1795, "gachaBeanKind": "SELECTABLE10"}
      )
    self.assertEqual(self.rows("userGachaPointList")[1795]["point"], 20)

  def test_four_star_ticket(self) -> None:
    def give_ticket(act: Action) -> None:
      act.put("userItemList", {"itemId": "GACHA_RANK_4_TICKET", "quantity": 1})

    actions.apply(self.store, self.user, give_ticket)
    answer = self.draw(1004, "RARE")
    self.assertEqual(answer["gachaAnimation"]["cardList"][0]["rarity"], 4)
    self.assertEqual(
      self.rows("userItemList")["GACHA_RANK_4_TICKET"]["quantity"], 0
    )
    # A banner without exchange offers collects no points.
    self.assertNotIn("userGachaPointList", answer)

  def test_pickup_banner_draws_without_a_choice(self) -> None:
    answer = self.draw(1900, "RARE10")
    self.assertEqual(len(answer["gachaAnimation"]["cardList"]), 10)

  def test_pickup_banner_rates_up_its_pilot(self) -> None:
    schedule = gacha.data().schedules[1900]
    kind = schedule["gachaKindList"][0]
    rng = random.Random(5)
    stars4 = [
      c
      for _ in range(300)
      for c in gacha.draw_cards(schedule, kind, [], rng)
      if gacha.data().cards[c]["rarity"]["rarityNum"] == 4
    ]
    # A third of the 4 stars are the rate-up pilot 499 (1 % of the 3 %).
    share = stars4.count(499) / len(stars4)
    self.assertGreater(share, 0.23)
    self.assertLess(share, 0.43)

  def test_ten_pull_guarantee_lands_anywhere(self) -> None:
    # Every 10-pull holds a 3 star or better, not always as the last card.
    schedule = gacha.data().schedules[1900]
    kind = schedule["gachaKindList"][0]
    rng = random.Random(7)
    cards = gacha.data().cards
    pulls = [gacha.draw_cards(schedule, kind, [], rng) for _ in range(100)]
    stars = [[cards[c]["rarity"]["rarityNum"] for c in p] for p in pulls]
    self.assertTrue(all(max(s) >= 3 for s in stars))
    self.assertTrue(any(s[9] < 3 for s in stars))

  def test_house_banner_with_a_limited_pilot(self) -> None:
    house = [
      rules.HouseBanner(id=9001, template=1004, rate_up=[403], description="x")
    ]
    gacha.configure(Path(self.tmp.name) / "master", house=house)
    banner = gacha.data().schedules[9001]
    self.assertEqual(
      (banner["gachaType"], banner["bonusCardIdList"]), ("PICKUP", [403])
    )
    self.assertEqual(banner["gachaKindList"][0]["gachaKindId"], 90011)
    self.assertEqual(
      gacha.data().schedules[1004]["gachaKindList"][0]["gachaKindId"], 1006
    )
    # Limited: taken out of the shared pool, only its own banner gives it.
    self.assertEqual(gacha.data().standard[4], [401, 402])

  def test_rates_popup_lists_every_pilot_with_its_rate(self) -> None:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    answer = self.run_action("gacha/probability", {"gachaScheduleId": 1795})
    self.assertEqual(
      sorted(c["cardId"] for c in answer["gachaDrawList"]),
      [101, 201, 301, 401, 402, 403],
    )
    normal, guaranteed = answer["gachaProbabilityList"]
    self.assertEqual(normal["displayName"], "通常")
    self.assertEqual(guaranteed["lotteryMap"], {"CARD_4": 30, "CARD_3": 970})
    rates = {
      e["gachaResult"]["cardId"]: e["probability"]
      for e in normal["cardProbabilityList"]
    }
    # 3 % for 4 stars: 1 % for each pick-up (pickup_rate), the rest for the third.
    self.assertEqual(
      (rates[401], rates[402], rates[403]), ("1.00000", "1.00000", "1.00000")
    )
    self.assertEqual(
      (rates[101], rates[201], rates[301]), ("42.00000", "40.00000", "15.00000")
    )
    rates = {
      e["gachaResult"]["cardId"]: e["probability"]
      for e in guaranteed["cardProbabilityList"]
    }
    self.assertEqual((rates[101], rates[301]), ("0.00000", "97.00000"))

  def test_truncated_rates(self) -> None:
    self.assertEqual(gacha.truncated(3 / 167), "0.01796")
    self.assertEqual(gacha.truncated(42 / 9), "4.66666")
    self.assertEqual(gacha.truncated(0), "0.00000")

  def test_bonus_kmf_is_new_then_core_luminous(self) -> None:
    data = Path(self.tmp.name) / "gacha.json"
    kmf = {"knightmareFrameId": 50, "knightmareFrameJpName": "KMF 50"}
    data.write_text(json.dumps({"banners": {}, "bonusKmf": {"301": kmf}}))
    gacha.configure(Path(self.tmp.name) / "master", data)
    entries: list[Json] = []

    def pull_twice(act: Action) -> None:
      entries.extend(gacha.give(act, 301, "now") for _ in range(2))

    actions.apply(self.store, self.user, pull_twice)
    first, second = entries
    self.assertEqual(first["knightmareFrameJpName"], "KMF 50")
    self.assertNotIn("keyNum", first)  # a new KMF
    self.assertEqual(second["keyNum"], 1)  # owned now: core luminous
    kmfs = self.rows("userKnightmareFrameList")
    self.assertEqual([k["knightmareFrameId"] for k in kmfs.values()], [50])
    parts = self.rows("userKnightmareFrameCustomizeList").values()
    self.assertEqual(
      sorted((p["knightmareFrameCustomizeId"], p["selected"]) for p in parts),
      [(5001, True), (5002, False)],
    )
    self.assertEqual(self.rows("userKnightmareFrameKeyList")[50]["quantity"], 1)

  def test_bonus_kmf_from_the_rules(self) -> None:
    gacha.configure(Path(self.tmp.name) / "master", bonus_kmfs={301: 50})
    self.assertEqual(
      {k: v for k, v in gacha.card_entry(301).items() if "nightmare" in k},
      {
        "knightmareFrameId": 50,
        "knightmareFrameJpName": "KMF 50",
        "knightmareFrameEnName": "Kmf 50",
        "firstKnightmareFrameCustomizeId": 5001,  # the lower sortKey
        "firstKnightmareFrameCustomizeFieldId": 6,
        "firstKnightmareFrameCustomizeFieldTypeNo": 10,
      },
    )
    entries: list[Json] = []

    def pull_twice(act: Action) -> None:
      entries.extend(gacha.give(act, 301, "now") for _ in range(2))

    actions.apply(self.store, self.user, pull_twice)
    self.assertNotIn("keyNum", entries[0])  # a new KMF
    self.assertEqual(entries[1]["keyNum"], 1)  # owned now: core luminous
    kmfs = self.rows("userKnightmareFrameList")
    self.assertEqual([k["knightmareFrameId"] for k in kmfs.values()], [50])

  def test_a_captured_bonus_kmf_wins_over_the_rules(self) -> None:
    data = Path(self.tmp.name) / "gacha.json"
    kmf = {"knightmareFrameId": 60, "knightmareFrameJpName": "KMF 60"}
    data.write_text(json.dumps({"banners": {}, "bonusKmf": {"301": kmf}}))
    gacha.configure(Path(self.tmp.name) / "master", data, bonus_kmfs={301: 50})
    self.assertEqual(gacha.card_entry(301)["knightmareFrameId"], 60)

  def test_exchange_spends_the_banners_points(self) -> None:
    house = [
      rules.HouseBanner(
        id=9001,
        template=1004,
        rate_up=[403],
        description="x",
        exchange=[("CARD_403_1", 200), ("ITEM_GACHA_RANK_4_TICKET_1", 100)],
      )
    ]
    gacha.configure(Path(self.tmp.name) / "master", house=house)
    offers = [
      x for x in gacha.data().exchange if x["gachaScheduleIds"] == "9001"
    ]
    self.assertEqual([x["gachaExchangeId"] for x in offers], [900101, 900102])

    def points(act: Action) -> None:
      act.put("userGachaPointList", {"gachaScheduleId": 9001, "point": 300})

    actions.apply(self.store, self.user, points)
    answer = self.run_action(
      "gacha/exchange", {"gachaExchangeId": 900101, "num": 1}
    )
    # The reward waits in the present box; nothing else changes yet.
    self.assertNotIn("userCardList", answer)
    self.assertNotIn("presentList", answer)
    self.assertEqual(answer["userGachaPointList"][0]["point"], 100)
    with self.assertRaises(actions.ActionError):  # 100 left, 200 needed
      self.run_action("gacha/exchange", {"gachaExchangeId": 900101, "num": 1})
    self.run_action("gacha/exchange", {"gachaExchangeId": 900102, "num": 1})
    self.assertEqual(self.rows("userGachaPointList")[9001]["point"], 0)
    box = self.run_action("page/PresentList", {"page": 1})
    self.assertEqual(box["presentCount"], 2)
    kinds = {r["presentType"]: r for r in box["presentList"]}
    self.assertEqual(
      (kinds["CARD"]["cardId"], kinds["CARD"]["quantity"]), (403, 1)
    )
    self.assertEqual(kinds["ITEM"]["displayName"], "★4確定スカウトチケット")
    self.assertEqual(
      presents.count(lambda m: self.store.load_rows(self.user["snsUserId"], m)),
      2,
    )
    # Receive one, then the rest.
    answer = self.run_action(
      "present/receive", {"presentIds": [kinds["CARD"]["id"]]}
    )
    self.assertEqual(answer["receivedIds"], [kinds["CARD"]["id"]])
    self.assertEqual(
      answer["userCardList"][0]["cardId"], 403
    )  # the limited pilot
    answer = self.run_action("present/receive/all", {"total": 1})
    self.assertEqual(answer["receivedIds"], [kinds["ITEM"]["id"]])
    self.assertEqual(
      self.rows("userItemList")["GACHA_RANK_4_TICKET"]["quantity"], 1
    )
    self.assertEqual(
      self.run_action("page/PresentList", {"page": 1})["presentCount"], 0
    )
    history = self.run_action("page/PresentHistory", {"page": 1})["presentList"]
    self.assertEqual(len(history), 2)
    # Gone from the box: receiving it again fails.
    answer = self.run_action(
      "present/receive", {"presentIds": [kinds["CARD"]["id"]]}
    )
    self.assertTrue(answer["expired"])

  def test_exchanged_pilot_already_owned_becomes_rockets(self) -> None:
    def points(act: Action) -> None:
      act.put("userGachaPointList", {"gachaScheduleId": 1001, "point": 100})

    actions.apply(self.store, self.user, points)
    gacha.data().exchange.append(
      {
        "gachaExchangeId": 7,
        "gachaScheduleIds": "1001",
        "rewardCodes": "CARD_101_1",
        "needGachaPoint": 100,
      }
    )
    self.run_action("gacha/exchange", {"gachaExchangeId": 7, "num": 1})
    box = self.run_action("page/PresentList", {"page": 1})["presentList"]
    self.assertTrue(box[0]["convertedToUserCardLimitBreak"])  # flagged ahead
    self.assertEqual(box[0]["userCardLimitBreakNum"], 15)
    self.run_action("present/receive/all", {"total": 1})
    self.assertEqual(self.rows("userCardLimitBreakList")[101]["quantity"], 15)

  def test_house_banner_images_use_the_template(self) -> None:
    self.assertEqual(
      gacha.web_alias("image/gacha/title/attention_scout_9001.webp"),
      "image/gacha/title/attention_scout_1001.webp",
    )
    self.assertEqual(
      gacha.web_alias("image/other_9001.webp"), "image/other_9001.webp"
    )

  def test_pages_carry_banners_and_choices(self) -> None:
    self.run_action(
      "gacha/selectCard", {"gachaScheduleId": 1795, "cardIds": [401, 402]}
    )
    fields = gacha.page_fields(
      "GachaTop", lambda m: self.store.load_rows(self.user["snsUserId"], m), {}
    )
    self.assertEqual(
      [s["id"] for s in fields["gachaScheduleList"]],
      [1795, 1004, 1900, 1001, 1804],
    )
    self.assertEqual(fields["userGachaGroupList"][0]["cardIds"], [401, 402])
    self.assertIn("gachaExchangeList", fields)
    self.assertEqual(gacha.page_fields("MyPage", lambda m: [], {}), {})

  def kinds_at(self, banner: int) -> list[str]:
    fields = gacha.page_fields(
      "GachaTop",
      lambda m: self.store.load_rows(self.user["snsUserId"], m),
      self.store.load_object(self.user["snsUserId"], "gameUser") or {},
    )
    schedule = next(s for s in fields["gachaScheduleList"] if s["id"] == banner)
    return [k["beanKind"] for k in schedule["gachaKindList"]]

  def test_daily_pull_replaces_the_single_pull_until_midnight(self) -> None:
    with mock.patch.object(gacha, "now", return_value=DAY_17):
      self.assertEqual(self.kinds_at(1001), ["DAILY", "RARE10"])
      answer = self.draw(1001, "DAILY")
      self.assertEqual(len(answer["gachaAnimation"]["cardList"]), 1)
      money = {r: v["quantity"] for r, v in self.rows("userItemList").items()}
      self.assertEqual(money["PRESENTED_MONEY"], 2000)
      self.assertEqual(self.rows("userGachaPointList")[1001]["point"], 1)
      self.assertEqual(answer["gameUser"]["freeGachaAt"], DAY_17)
      self.assertEqual(self.kinds_at(1001), ["RARE", "RARE10"])
      with self.assertRaises(actions.ActionError):
        self.draw(1001, "DAILY")
    # 23:59 is still the same day in Japan, 00:00 is the next.
    with mock.patch.object(
      gacha, "now", return_value="2026-11-17T23:59:59+09:00"
    ):
      self.assertEqual(self.kinds_at(1001), ["RARE", "RARE10"])
    with mock.patch.object(
      gacha, "now", return_value="2026-11-18T00:00:00+09:00"
    ):
      self.assertEqual(self.kinds_at(1001), ["DAILY", "RARE10"])
      self.draw(1001, "DAILY")
    game_user = self.store.load_object(self.user["snsUserId"], "gameUser")
    self.assertEqual(
      game_user and game_user["freeGachaAt"],
      "2026-11-18T00:00:00+09:00",
    )
    self.assertEqual(self.rows("userGachaKindList")[1003]["totalCount"], 2)

  def test_daily_pull_is_in_the_history(self) -> None:
    with mock.patch.object(gacha, "now", return_value=DAY_17):
      self.draw(1001, "DAILY")
    entries = gacha.history_entries(self.stored_history())
    self.assertEqual([e["gachaBeanKind"] for e in entries], ["DAILY"])
    kinds = entries[0]["gachaSchedule"]["gachaKindList"]
    self.assertIn("DAILY", [k["beanKind"] for k in kinds])

  def test_stock_pull_gives_one_a_day_and_keeps_unused_ones(self) -> None:
    # The sixth day of banner 1804, as in the capture: 6 given, none drawn.
    with mock.patch.object(gacha, "now", return_value=DAY_17):
      actions.apply(self.store, self.user, gacha.refresh)
      row = self.rows("userGachaKindList")[3365]
      self.assertEqual((row["stockCount"], row["totalCount"]), (6, 0))
      answer = self.draw(1804, "RARE10")
      self.assertEqual(len(answer["gachaAnimation"]["cardList"]), 10)
      row = self.rows("userGachaKindList")[3365]
      self.assertEqual((row["stockCount"], row["totalCount"]), (6, 1))
      items = self.rows("userItemList")
      self.assertEqual(items["PRESENTED_MONEY"]["quantity"], 2000)
    # Never more than `times`, also after the banner has ended.
    with mock.patch.object(
      gacha, "now", return_value="2026-12-30T10:00:00+09:00"
    ):
      actions.apply(self.store, self.user, gacha.refresh)
      self.assertEqual(self.rows("userGachaKindList")[3365]["stockCount"], 20)

  def test_stock_pull_is_refused_when_none_is_left(self) -> None:
    with mock.patch.object(
      gacha, "now", return_value="2026-11-12T18:23:02+09:00"
    ):
      self.draw(1804, "RARE10")
      with self.assertRaises(actions.ActionError):
        self.draw(1804, "RARE10")
    with (
      mock.patch.object(gacha, "now", return_value="2026-11-11T18:00:00+09:00"),
      self.assertRaises(actions.ActionError),
    ):
      self.draw(1804, "RARE10")
    self.assertEqual(self.rows("userGachaKindList")[3365]["totalCount"], 1)


if __name__ == "__main__":
  unittest.main()
