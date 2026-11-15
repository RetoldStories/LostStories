"""Tests for training (training.py): rooms, actions, card levels.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from offline_server import actions, training
from offline_server.store import Store


def room(room_id, condition):
  levels = [
    {
      "trainingReinforcementId": 1,
      "bonusReinforcementType": kind,
      "trainingLevel": lv,
      "trainingCorrectionValue": 1 + lv / 10,
      **(
        {
          "trainingReinforcedMaterial1": "NOTE",
          "trainingReinforcedMaterialCount1": 30,
        }
        if lv
        else {}
      ),
    }
    for kind in ("ATTRIBUTE", "RARE_ONE")
    for lv in range(3)
  ]
  return {
    "trainingRoomId": room_id,
    "trainingReward": {
      "trainingRewardExp": 100,
      "genericCode1": "EXP",
      "itemNum1": 1,
      "dropRate1": 500,
    },
    "trainingReinforcements": levels,
    "openConditionGroupId": condition,
    "openConditionGroupList": ["..."],
  }


DATA = {
  "rooms": [room(1, 105), room(2, 107), room(3, 108)],
  # Total experience at each level: level 2 at 100, level 3 at 300, ...
  "expArr": {"RARE_1": [0, 100, 300, 600, 1000]},
  "growth": {"BALANCE": {"NEAR": 1, "FAR": 1, "HP": 1, "DEF": 1}},
}
CARD = {
  "cardId": 1,
  "attribute": "KNIGHT",
  "growthType": "BALANCE",
  "rarity": {
    "rarity": "RARE_1",
    "rarityNum": 1,
    "bonusReinforcementType": "RARE_ONE",
    "maxCardLevelList": [4],
  },
  "hp": 1000,
  "defenseAdjust": 500,
  "nearAttackAdjust": 800,
  "farAttackAdjust": 400,
  "avoidRate": 1000,
  "blockNum": 1,
  "nearHitAccuracy": 1000,
  "farHitAccuracy": 1000,
  "nearAttackInterval": 1200,
  "farAttackInterval": 1200,
  "cost": 8,
  "relocationTime": 5000,
  "strength": 400,
  "revisionGroup": {},
  "cardLevelBonus": {"boostList": []},
}
MASTER = {
  "cardList": [CARD],
  "itemList": [
    {"itemId": "EXP", "name": "強化素材"},
    {"itemId": "SKIP_TRAINING", "name": "スキップ"},
    {"itemId": "NOTE", "name": "ノート"},
  ],
}


class Dice:
  """Stands in for random: a fixed result, drops always or never."""

  def __init__(self, grade="GOOD", drop=False):
    self.grade = grade
    self.drop = drop

  def choices(self, population, weights):
    return [self.grade]

  def randrange(self, n):
    return 0 if self.drop else n - 1


class TrainingTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    (root / "master").mkdir()
    for name, rows in MASTER.items():
      (root / "master" / f"{name}.json").write_text(json.dumps(rows))
    (root / "training.json").write_text(json.dumps(DATA))
    training.configure(root / "training.json", root / "master")
    self.store = Store(root / "test.sqlite3")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.account(rank=20, items={"SKIP_TRAINING": 1, "NOTE": 40})

  def tearDown(self):
    training.DATA = None
    self.store.db.close()
    self.tmp.cleanup()

  def account(self, rank, items, quest=False):
    def fill(act):
      act.set("gameUser", {"rank": rank})
      act.put(
        "userCardList",
        {
          "userCardId": "c1",
          "cardId": 1,
          "level": 1,
          "experience": 0,
          "lbCount": 0,
          "revision": 0,
          **{k: CARD[k] for k in training.BOOSTS.values()},
        },
      )
      for item_id, num in items.items():
        act.put("userItemList", {"itemId": item_id, "quantity": num})
      if quest:
        act.put("userQuestList", {"questId": 102022, "questStatus": "CLEARED"})

    actions.apply(self.store, self.user, fill)
    actions.apply(self.store, self.user, training.refresh)

  def run_action(self, name, body=None):
    return actions.run(self.store, name, self.user["snsUserId"], body or {})

  def rows(self, model):
    return {
      r[actions.KEYS[model]]: r
      for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def collect(self, room_id, dice):
    def go(act):
      training.complete(act, {"trainingRoomId": room_id}, rng=dice)

    actions.apply(self.store, self.user, go)

  def test_rooms_open_by_their_conditions(self):
    rooms = self.rows("userTrainingList")
    self.assertEqual(rooms[1]["status"], "NOT_OPENED")  # main story 2-22
    self.assertEqual(rooms[2]["status"], training.OPENED)  # rank 20
    self.assertEqual(rooms[3]["status"], "NOT_OPENED")  # rank 40
    self.assertEqual(rooms[2]["trainingRoom"]["trainingRoomId"], 2)
    self.account(rank=20, items={}, quest=True)
    self.assertEqual(
      self.rows("userTrainingList")[1]["status"], training.OPENED
    )

  def test_locked_room_refuses(self):
    with self.assertRaises(actions.ActionError):
      self.run_action(
        "training/start",
        {
          "trainingRoomId": 3,
          "trainingTimeType": "ONE_HOUR",
          "userCardIdList": ["c1"],
        },
      )

  def test_start_finish_early_and_collect(self):
    answer = self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "THREE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    row = answer["userTrainingList"][0]
    self.assertEqual(row["status"], "TRAINING")
    start = datetime.fromisoformat(row["startedAt"])
    end = datetime.fromisoformat(row["scheduledCompletionTime"])
    self.assertEqual(end - start, timedelta(hours=3))
    with self.assertRaises(actions.ActionError):
      self.run_action("training/complete", {"trainingRoomId": 2})
    answer = self.run_action("training/immediate", {"trainingRoomId": 2})
    self.assertEqual(answer["userTrainingList"][0]["status"], "IMMEDIATE")
    self.assertEqual(answer["userItemList"][0]["quantity"], 0)
    # 100 x 3 h x GREAT 1.5 = 450: level 3 (from 300), 150 into it.
    self.collect(2, Dice("GREAT", drop=True))
    card = self.rows("userCardList")["c1"]
    self.assertEqual((card["level"], card["experience"]), (3, 150))
    self.assertGreater(card["hp"], CARD["hp"])
    row = self.rows("userTrainingList")[2]
    self.assertEqual(
      (row["status"], row["completionStatus"]), ("COMPLETION", "GREAT")
    )
    self.assertEqual(row["payedRewardCodeList"][0]["rewardCode"], "ITEM_EXP_3")
    self.assertEqual(self.rows("userItemList")["EXP"]["quantity"], 3)
    self.assertEqual(row["userCardId1"], "c1")  # kept for training again

  def test_level_stops_at_the_cap(self):
    self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "TWELVE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    self.run_action("training/immediate", {"trainingRoomId": 2})
    self.collect(2, Dice("EXCELLENT"))  # 3600 experience, cap level 4
    card = self.rows("userCardList")["c1"]
    self.assertEqual((card["level"], card["experience"]), (4, 0))

  def test_no_skip_ticket_leaves_the_account_unchanged(self):
    self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "ONE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    self.run_action("training/immediate", {"trainingRoomId": 2})
    self.collect(2, Dice())
    self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "ONE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    with self.assertRaises(actions.ActionError):
      self.run_action("training/immediate", {"trainingRoomId": 2})
    self.assertEqual(self.rows("userTrainingList")[2]["status"], "TRAINING")

  def test_bonus_level_up_costs_notes_and_raises_the_gain(self):
    answer = self.run_action(
      "training/pilotBonusLvUp", {"trainingRoomId": 2, "attribute": "KNIGHT"}
    )
    self.assertEqual(answer["userTrainingList"][0]["pilotTypeBonusKnight"], 1)
    self.assertEqual(answer["userItemList"][0]["quantity"], 10)
    with self.assertRaises(actions.ActionError):  # 10 notes left, 30 needed
      self.run_action(
        "training/rarityBonusLvUp", {"trainingRoomId": 2, "rarity": "RARE_ONE"}
      )
    self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "ONE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    self.run_action("training/immediate", {"trainingRoomId": 2})
    self.collect(2, Dice())  # 100 x 1.1 (type level 1) = 110
    card = self.rows("userCardList")["c1"]
    self.assertEqual((card["level"], card["experience"]), (2, 10))

  def test_reset_clears_the_pilots(self):
    self.run_action(
      "training/start",
      {
        "trainingRoomId": 2,
        "trainingTimeType": "ONE_HOUR",
        "userCardIdList": ["c1"],
      },
    )
    self.run_action("training/immediate", {"trainingRoomId": 2})
    self.collect(2, Dice())
    answer = self.run_action("training/reset", {"trainingRoomId": 2})
    self.assertNotIn("userCardId1", answer["userTrainingList"][0])


if __name__ == "__main__":
  unittest.main()
