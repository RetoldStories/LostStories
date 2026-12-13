"""Tests for pilot enforcement (cards.py): experience, trust, limit break,
features, revision, flags, and a replay of the capture of 2026-12-06.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from offline_server import actions, cards, training
from offline_server.actions import Action, ActionError
from offline_server.store import Store
from offline_server.wire import Json

ROOT = Path(__file__).resolve().parents[3]
STATS = {
  "hp": 1000,
  "defenseAdjust": 100,
  "avoidRate": 0,
  "blockNum": 1,
  "nearAttackAdjust": 100,
  "nearHitAccuracy": 1000,
  "nearAttackInterval": 1000,
  "farAttackAdjust": 100,
  "farHitAccuracy": 1000,
  "farAttackInterval": 1000,
  "cost": 10,
  "relocationTime": 1000,
}
CARD: Json = {
  **STATS,
  "cardId": 1,
  "charaId": 5,
  "defaultCostumeId": 50,
  "attribute": "QUEEN",
  "growthType": "FLAT",
  "strength": 100,
  "cardLevelBonus": {"boostList": []},
  "cardFeatureList": [
    {
      "cardFeatureId": 7,
      "cardFeatureItem": {
        "needGold": 50,
        "needItemId1": "BADGE",
        "needQuantity1": 3,
      },
    }
  ],
  "rarity": {
    "rarity": "RARE_4",
    "maxCardLevelList": [5, 7],
    "maxLbCount": 1,
    "maxRevision": 2,
    "maxBondsLevel": 3,
    "useUniqueLimitBreakNumList": [4],
    "useCommonLimitBreakItemMap": {"LIMIT_BREAK_RANK_4": [6]},
    "neededGoldLimitBreakList": [1000],
    "disassembleNum": 2,
  },
  "revisionGroup": {
    "revision1": {
      "boostCode1": "HP",
      "boostValue1": "175",
      "boostCode2": "MASTER_LEVEL_EXP",
      "boostValue2": "1",
      "needGold": 300,
      "needItemId1": "CRYSTAL",
      "needQuantity1": 20,
    },
    "revision2": {
      "boostCode1": "HP",
      "boostValue1": "175",
      "needGold": 600,
      "needItemId1": "CRYSTAL",
      "needQuantity1": 30,
    },
  },
}
# Total experience per level 1 to 7: 100 for each level.
EXPERIENCE = [0, 100, 200, 300, 400, 500, 600]
GROWTH = {"FLAT": {"NEAR": 0, "FAR": 0, "HP": 0, "DEF": 0}}
COSTUMES: dict[int, Json] = {
  50: {"costumeId": 50, "charaId": 5, "type": "CARD"},
  51: {"costumeId": 51, "charaId": 5, "type": "CHARA"},
  52: {"costumeId": 52, "charaId": 6, "type": "CHARA"},
  53: {"costumeId": 53, "charaId": 5, "type": "CHARA"},
}
ITEMS = {"EXP": 10, "EXP_P": 10, "TRUST_EXP": 5, "CRYSTAL": 100, "BADGE": 5}


def card_row(**fields: object) -> Json:
  return {
    **STATS,
    "userCardId": "PILOT",
    "cardId": 1,
    "level": 1,
    "experience": 0,
    "lbCount": 0,
    "revision": 0,
    "bondsLevel": 1,
    "bondsPoint": 0,
    "strength": 100,
    "favorite": False,
    "isArchiveNew": True,
    "unlockedFeatureIdList": [],
    **fields,
  }


class CardsTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    training.DATA = training.TrainingData(
      rooms={},
      exp={"RARE_4": EXPERIENCE},
      growth=GROWTH,
      cards={1: CARD},
      items={},
    )
    cards.COSTUMES.update(COSTUMES)
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

    def fill(act: Action) -> None:
      act.put("userCardList", card_row())
      act.put("userCostumeList", {"costumeId": 51})
      act.put("userCharaList", {"charaId": 5, "bookmarkCostume": False})
      for item_id, quantity in {**ITEMS, "GOLD": 5000}.items():
        act.put("userItemList", {"itemId": item_id, "quantity": quantity})
      act.put("userCardLimitBreakList", {"cardId": 1, "quantity": 4})

    actions.apply(self.store, self.user, fill)

  def tearDown(self) -> None:
    training.DATA = None
    cards.COSTUMES.clear()
    self.tmp.cleanup()

  def run_action(self, name: str, **body: object) -> Json:
    return actions.run(
      self.store,
      name,
      self.user["snsUserId"],
      {"userCardId": "PILOT", **body},
    )

  def rows(self, model: str) -> dict[Any, Json]:
    return {
      r[actions.KEYS[model]]: r
      for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def pilot(self) -> Json:
    return self.rows("userCardList")["PILOT"]

  def quantity(self, item_id: str) -> int:
    return self.rows("userItemList")[item_id]["quantity"]

  def test_experience_levels_up_and_takes_the_items(self) -> None:
    answer = self.run_action(
      "card/enforce/experience", useItem={"EXP": 2, "EXP_P": 1}
    )
    # 2 * 100 + 1 * 250 = 450: level 5 with 50 over, as the table says.
    self.assertEqual(
      (self.pilot()["level"], self.pilot()["experience"]), (5, 0)
    )
    self.assertEqual(answer["enforceResult"], "GOOD")
    self.assertEqual((self.quantity("EXP"), self.quantity("EXP_P")), (8, 9))
    self.assertEqual(answer["userCardList"][0]["userCardId"], "PILOT")

  def test_experience_stops_at_the_limit_break_cap(self) -> None:
    self.run_action("card/enforce/experience", useItem={"EXP_P": 4})
    self.assertEqual(self.pilot()["level"], 5)
    with self.assertRaises(ActionError):
      self.run_action("card/enforce/experience", useItem={"EXP": 1})
    self.assertEqual(self.quantity("EXP"), 10)

  def test_a_refusal_leaves_the_account_as_it_was(self) -> None:
    for body in ({"EXP": 11}, {"EXP": 0}, {"GOLD": 1}, "EXP"):
      with self.assertRaises(ActionError):
        self.run_action("card/enforce/experience", useItem=body)
    self.assertEqual((self.pilot()["level"], self.quantity("EXP")), (1, 10))

  def test_trust_points_fill_the_ranks_of_the_game_table(self) -> None:
    # Rank 1 needs 100 points, rank 2 150, at 50 points an item (the rarity
    # of the test card stops at rank 3).
    self.run_action("card/enforce/bonds", useItem={"TRUST_EXP": 1})
    self.assertEqual(
      (self.pilot()["bondsLevel"], self.pilot()["bondsPoint"]), (1, 50)
    )
    self.run_action("card/enforce/bonds", useItem={"TRUST_EXP": 1})
    self.assertEqual(
      (self.pilot()["bondsLevel"], self.pilot()["bondsPoint"]), (2, 0)
    )
    # Only the three items the last rank needs are taken.
    self.run_action("card/enforce/bonds", useItem={"TRUST_EXP": 5})
    self.assertEqual(
      (self.pilot()["bondsLevel"], self.pilot()["bondsPoint"]), (3, 0)
    )
    self.assertEqual(self.quantity("TRUST_EXP"), 0)
    with self.assertRaises(ActionError):
      self.run_action("card/enforce/bonds", useItem={"TRUST_EXP": 1})

  def test_limit_break_with_the_pilots_own_items(self) -> None:
    self.run_action("card/enforce/limitBreak", limitBreakType="UNIQUE")
    self.assertEqual(self.pilot()["lbCount"], 1)
    self.assertEqual(self.rows("userCardLimitBreakList")[1]["quantity"], 0)
    self.assertEqual(self.quantity(cards.GOLD), 4000)
    with self.assertRaises(ActionError):
      self.run_action("card/enforce/limitBreak", limitBreakType="UNIQUE")
    # The cap went from level 5 to 7.
    self.run_action("card/enforce/experience", useItem={"EXP_P": 4})
    self.assertEqual(self.pilot()["level"], 7)

  def test_limit_break_with_the_common_item(self) -> None:
    def give(act: Action) -> None:
      act.put("userItemList", {"itemId": "LIMIT_BREAK_RANK_4", "quantity": 6})

    actions.apply(self.store, self.user, give)
    self.run_action("card/enforce/limitBreak", limitBreakType="COMMON")
    self.assertEqual(self.quantity("LIMIT_BREAK_RANK_4"), 0)
    self.assertEqual(self.pilot()["lbCount"], 1)

  def test_revision_costs_and_adds_its_boosts(self) -> None:
    self.run_action("card/enforce/revision")
    self.assertEqual(self.pilot()["revision"], 1)
    self.assertEqual(self.pilot()["hp"], 1175)
    # The class goes up every three revisions (all 44 captured rows agree).
    self.assertEqual(self.pilot()["revisionClass"], 1)
    self.assertEqual(
      (self.quantity("GOLD"), self.quantity("CRYSTAL")), (4700, 80)
    )
    rank = self.rows("userCardAttributeRankList")["QUEEN"]
    # Rank 1 needs one experience: the boost raises it to rank 2.
    self.assertEqual((rank["level"], rank["exp"]), (2, 0))
    self.assertEqual(rank["nextCardAttributeRank"], {"id": 3, "exp": 1})
    self.run_action("card/enforce/revision")
    with self.assertRaises(ActionError):
      self.run_action("card/enforce/revision")
    self.assertEqual(self.pilot()["hp"], 1350)
    self.assertEqual(self.pilot()["revisionClass"], 1)

  def test_revision_without_the_items_changes_nothing(self) -> None:
    def spend(act: Action) -> None:
      act.put("userItemList", {"itemId": "CRYSTAL", "quantity": 19})

    actions.apply(self.store, self.user, spend)
    with self.assertRaises(ActionError):
      self.run_action("card/enforce/revision")
    self.assertEqual(
      (self.pilot()["revision"], self.quantity("GOLD")), (0, 5000)
    )

  def test_a_feature_unlocks_once(self) -> None:
    self.run_action("card/enforce/feature", cardFeatureId=7)
    self.assertEqual(self.pilot()["unlockedFeatureIdList"], [7])
    self.assertEqual((self.quantity("GOLD"), self.quantity("BADGE")), (4950, 2))
    for feature in (7, 8):
      with self.assertRaises(ActionError):
        self.run_action("card/enforce/feature", cardFeatureId=feature)

  def test_disassembling_rockets_pays_the_rarity_rate(self) -> None:
    answer = self.run_action(
      "card/disassemble/limitBreak", disassembleList=[{"cardId": 1, "num": 3}]
    )
    self.assertEqual(self.quantity("LIMIT_BREAK_MEDAL"), 6)
    self.assertEqual(self.rows("userCardLimitBreakList")[1]["quantity"], 1)
    self.assertEqual(answer["userCardLimitBreakList"][0]["quantity"], 1)

  def test_disassembling_what_is_not_there_changes_nothing(self) -> None:
    for chosen in (
      [],
      [{"cardId": 1, "num": 5}],
      [{"cardId": 1, "num": 0}],
      [{"cardId": 2, "num": 1}],
      [{"cardId": 1, "num": 1}, {"cardId": 1, "num": 1}],
    ):
      with self.assertRaises(ActionError):
        self.run_action("card/disassemble/limitBreak", disassembleList=chosen)
    self.assertEqual(self.rows("userCardLimitBreakList")[1]["quantity"], 4)
    self.assertNotIn("LIMIT_BREAK_MEDAL", self.rows("userItemList"))

  def test_dress_up_needs_an_owned_costume_of_the_same_character(self) -> None:
    self.run_action("card/costume/dressUp", costumeId=51)
    self.assertEqual(self.pilot()["costumeId"], 51)
    # The pilot's own card costume is owned through the pilot.
    self.run_action("card/costume/dressUp", costumeId=50)
    self.assertEqual(self.pilot()["costumeId"], 50)
    for costume_id in (52, 53, 99, "51"):
      with self.assertRaises(ActionError):
        self.run_action("card/costume/dressUp", costumeId=costume_id)
    self.assertEqual(self.pilot()["costumeId"], 50)

  def test_the_costume_bookmark_follows_the_character(self) -> None:
    answer = self.run_action("chara/addBookmarkCostume", charaId=5)
    self.assertTrue(answer["userCharaList"][0]["bookmarkCostume"])
    self.run_action("chara/removeBookmarkCostume", charaId=5)
    self.assertFalse(self.rows("userCharaList")[5]["bookmarkCostume"])
    with self.assertRaises(ActionError):
      self.run_action("chara/addBookmarkCostume", charaId=9)

  def test_flags_and_unknown_pilots(self) -> None:
    self.run_action("card/addFavorite")
    self.assertTrue(self.pilot()["favorite"])
    self.run_action("card/removeFavorite")
    self.assertFalse(self.pilot()["favorite"])
    self.run_action("card/archive/view")
    self.assertFalse(self.pilot()["isArchiveNew"])
    with self.assertRaises(ActionError):
      actions.run(
        self.store,
        "card/addFavorite",
        self.user["snsUserId"],
        {"userCardId": "NOBODY"},
      )


CAPTURE = ROOT.parent / "data/sources/captures/level"
TRAINING = ROOT.parent / "data/build/game-data/training.json"
MASTER = ROOT.parent / "data/build/webapp/master"


@unittest.skipUnless(
  CAPTURE.is_dir() and TRAINING.is_file() and MASTER.is_dir(),
  "needs the capture of 2026-12-06 and the prepared training data",
)
class CapturedLevellingTest(unittest.TestCase):
  """The four experience enforcements and the revision of the capture, run
  from the state after the first one, against the real master data."""

  def load(self, name: str) -> Json:
    return json.loads((CAPTURE / name).read_text(encoding="utf-8"))

  def test_replay(self) -> None:
    training.configure(TRAINING, MASTER)
    self.addCleanup(setattr, training, "DATA", None)
    first = self.load("023_card_enforce_experience.response.json")
    answers = {
      n: self.load(f"{n}.response.json")
      for n in (
        "024_card_enforce_experience",
        "025_card_enforce_experience",
        "026_card_enforce_experience",
        "027_card_enforce_revision",
      )
    }
    with tempfile.TemporaryDirectory() as tmp:
      store = Store(Path(tmp) / "accounts")
      user = store.create_user(viewer_id="1", tutorial_id=None)
      row = first["userCardList"][0]
      # The items before each call: what the answer says plus what it took.
      before = {"EXP": 2283 + 1, "EXP_P": 1448 + 1, "EXP_PP": 406 + 1}
      before.update(GOLD=35900 + 3750, CARD_CRYSTAL_QUEEN_BRONZE=270 + 20)

      def fill(act: Action) -> None:
        act.put("userCardList", row)
        for item_id, quantity in before.items():
          act.put("userItemList", {"itemId": item_id, "quantity": quantity})
        act.put(
          "userCardAttributeRankList",
          {"attribute": "QUEEN", "level": 10, "exp": 0},
        )

      actions.apply(store, user, fill)
      got: Json = {}
      for name, answer in answers.items():
        request = self.load(f"{name}.request.json")
        path = name.split("_", 1)[1].replace("_", "/")
        got = actions.run(store, path, user["snsUserId"], request)
        want = answer["userCardList"][0]
        have = got["userCardList"][0]
        for field in (
          "level",
          "experience",
          "revision",
          "hp",
          "farAttackAdjust",
          "cost",
          "cardSkillLevel1",
          "cardSkillLevel2",
        ):
          self.assertEqual(have[field], want[field], f"{name} {field}")
        # Strength is the client's own formula, a few points off the real one.
        self.assertLess(abs(have["strength"] - want["strength"]), 4, name)
        want_items = {
          i["itemId"]: i["quantity"] for i in answer["userItemList"]
        }
        have_items = {i["itemId"]: i["quantity"] for i in got["userItemList"]}
        self.assertEqual(have_items, want_items, name)
      rank: Json = got["userCardAttributeRankList"][0]
      want_rank = answers["027_card_enforce_revision"][
        "userCardAttributeRankList"
      ][0]
      self.assertEqual(
        {k: rank[k] for k in ("level", "exp", "nextCardAttributeRank")},
        {k: want_rank[k] for k in ("level", "exp", "nextCardAttributeRank")},
      )


CAPTURE_3 = ROOT.parent / "data/sources/captures/pilot"


@unittest.skipUnless(
  CAPTURE_3.is_dir() and TRAINING.is_file() and MASTER.is_dir(),
  "needs the capture of 2026-12-06 (pilot) and the prepared training data",
)
class CapturedPilotActionsTest(unittest.TestCase):
  """The captured rocket conversions, costume change and bookmarks."""

  def load(self, name: str) -> Json:
    return json.loads((CAPTURE_3 / name).read_text(encoding="utf-8"))

  def test_replay(self) -> None:
    training.configure(TRAINING, MASTER)
    cards.configure(MASTER)
    self.addCleanup(setattr, training, "DATA", None)
    self.addCleanup(cards.COSTUMES.clear)
    with tempfile.TemporaryDirectory() as tmp:
      store = Store(Path(tmp) / "accounts")
      user = store.create_user(viewer_id="1", tutorial_id=None)
      sns = user["snsUserId"]
      medals = "LIMIT_BREAK_MEDAL"
      for stem in (
        "049_card_disassemble_limitBreak",
        "050_card_disassemble_limitBreak",
        "051_card_disassemble_limitBreak",
      ):
        request = self.load(f"{stem}.request.json")
        want = self.load(f"{stem}.response.json")
        entry = request["disassembleList"][0]
        rate = training.data().cards[entry["cardId"]]["rarity"][
          "disassembleNum"
        ]
        after = want["userItemList"][0]["quantity"]

        def fill(
          act: Action, entry: Json = entry, after: int = after, rate: int = rate
        ) -> None:
          act.put(
            "userCardLimitBreakList",
            {"cardId": entry["cardId"], "quantity": entry["num"]},
          )
          act.put(
            "userItemList",
            {"itemId": medals, "quantity": after - entry["num"] * rate},
          )

        actions.apply(store, user, fill)
        have = actions.run(store, "card/disassemble/limitBreak", sns, request)
        self.assertEqual(have["userItemList"][0]["quantity"], after, stem)
        self.assertEqual(
          have["userCardLimitBreakList"][0]["quantity"],
          want["userCardLimitBreakList"][0]["quantity"],
          stem,
        )
      dress = self.load("014_card_costume_dressUp.request.json")
      row = self.load("014_card_costume_dressUp.response.json")["userCardList"][
        0
      ]

      def wear(act: Action) -> None:
        act.put("userCardList", {**row, "costumeId": row["cardId"]})
        act.put("userCostumeList", {"costumeId": dress["costumeId"]})
        act.put("userCharaList", {"charaId": 103, "bookmarkCostume": False})

      actions.apply(store, user, wear)
      have = actions.run(store, "card/costume/dressUp", sns, dress)
      self.assertEqual(have["userCardList"][0]["costumeId"], dress["costumeId"])
      marked = actions.run(
        store, "chara/addBookmarkCostume", sns, {"charaId": 103}
      )
      self.assertEqual(marked["userCharaList"][0]["bookmarkCostume"], True)


CAPTURE_2 = ROOT.parent / "data/sources/captures/level2"


@unittest.skipUnless(
  CAPTURE_2.is_dir() and TRAINING.is_file() and MASTER.is_dir(),
  "needs the capture of 2026-12-06 (second) and the prepared training data",
)
class SecondCapturedLevellingTest(unittest.TestCase):
  """Every experience, limit break and revision of the second capture (12
  pilots) run from the pilot's row in its previous answer, with plenty of
  items, against the real master data."""

  def test_replay(self) -> None:
    training.configure(TRAINING, MASTER)
    self.addCleanup(setattr, training, "DATA", None)
    plenty = 10**9
    last: dict[str, Json] = {}
    compared = 0
    with tempfile.TemporaryDirectory() as tmp:
      store = Store(Path(tmp) / "accounts")
      user = store.create_user(viewer_id="1", tutorial_id=None)
      for request_file in sorted(
        CAPTURE_2.glob("*_card_enforce_*.request.json")
      ):
        stem = request_file.name.removesuffix(".request.json")
        request: Json = json.loads(request_file.read_text(encoding="utf-8"))
        answer: Json = json.loads(
          (CAPTURE_2 / f"{stem}.response.json").read_text(encoding="utf-8")
        )
        want: Json = answer["userCardList"][0]
        before = last.get(request["userCardId"])
        last[request["userCardId"]] = want
        if before is None:
          continue

        def fill(act: Action, before: Json = before) -> None:
          act.put("userCardList", before)
          for item_id in training.data().items:
            act.put("userItemList", {"itemId": item_id, "quantity": plenty})
          act.put(
            "userCardLimitBreakList",
            {"cardId": before["cardId"], "quantity": plenty},
          )

        actions.apply(store, user, fill)
        path = stem.split("_", 1)[1].replace("_", "/")
        have: Json = actions.run(store, path, user["snsUserId"], request)[
          "userCardList"
        ][0]
        for field in (
          "level", "experience", "revision", "revisionClass", "lbCount", "hp",
          "nearAttackAdjust", "farAttackAdjust", "defenseAdjust", "cost",
          "avoidRate", "blockNum", "relocationTime", "cardSkillLevel1",
          "cardSkillLevel2", "cardSkillLocked1", "cardSkillLocked2",
        ):  # fmt: skip
          self.assertEqual(have[field], want[field], f"{stem} {field}")
        # Strength is the client's formula: within 2 percent of the real one.
        self.assertLess(
          abs(have["strength"] / want["strength"] - 1), 0.02, stem
        )
        compared += 1
    self.assertGreater(compared, 25)


CAPTURE_4 = ROOT.parent / "data/sources/captures/news"


@unittest.skipUnless(
  CAPTURE_3.is_dir()
  and CAPTURE_4.is_dir()
  and TRAINING.is_file()
  and MASTER.is_dir(),
  "needs the captures of 2026-12-06 (pilot) and 2026-12-07 (news) and the "
  "prepared training data",
)
class NewsCapturedExperienceTest(unittest.TestCase):
  """The experience call of 2026-12-07 (level 60 to 64), run with exactly
  the captured items from the pilot's row in the capture of 2026-12-06."""

  def test_replay(self) -> None:
    training.configure(TRAINING, MASTER)
    self.addCleanup(setattr, training, "DATA", None)
    stem = "13_card_enforce_experience"
    request: Json = json.loads(
      (CAPTURE_4 / f"{stem}.request.json").read_text(encoding="utf-8")
    )
    answer: Json = json.loads(
      (CAPTURE_4 / f"{stem}.response.json").read_text(encoding="utf-8")
    )
    old: Json = json.loads(
      (CAPTURE_3 / "060_card_enforce_revision.response.json").read_text(
        encoding="utf-8"
      )
    )
    # Four limit breaks were done between the two captures, unrecorded.
    before = next(
      c for c in old["userCardList"] if c["userCardId"] == request["userCardId"]
    ) | {"lbCount": 4}
    want: Json = answer["userCardList"][0]
    with tempfile.TemporaryDirectory() as tmp:
      store = Store(Path(tmp) / "accounts")
      user = store.create_user(viewer_id="1", tutorial_id=None)

      def fill(act: Action) -> None:
        act.put("userCardList", before)
        for item_id, quantity in request["useItem"].items():
          act.put("userItemList", {"itemId": item_id, "quantity": quantity})

      actions.apply(store, user, fill)
      have: Json = actions.run(
        store, "card/enforce/experience", user["snsUserId"], request
      )
    card: Json = have["userCardList"][0]
    for field in want.keys() - {"strength"}:
      self.assertEqual(card[field], want[field], field)
    # Strength is the client's formula: within 2 percent of the real one.
    self.assertLess(abs(card["strength"] / want["strength"] - 1), 0.02)
    self.assertEqual(
      sorted((i["itemId"], i["quantity"]) for i in have["userItemList"]),
      sorted((i["itemId"], i["quantity"]) for i in answer["userItemList"]),
    )
    self.assertEqual(have["enforceResult"], answer["enforceResult"])


if __name__ == "__main__":
  unittest.main()
