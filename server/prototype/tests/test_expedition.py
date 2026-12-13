"""Tests for the expeditions (expedition.py): the sortie and its daily limit,
the stages with their carried HP and rewards, return and skip, and a replay of
the skip captured on 2026-12-06 (area 188).

Standard library only: hatch run python -m unittest discover tests
"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from test_battles import (
  LEVELS,
  MASTER,
  QUEST,
  QUEST_DATA,
  BattlesTest,
)

from offline_server import actions, battles, expedition, quests
from offline_server.actions import Action, ActionError
from offline_server.battles import BattleData
from offline_server.quests import QuestData
from offline_server.store import JAPAN, Store
from offline_server.wire import Json

ROOT = Path(__file__).resolve().parents[3]
CAPTURE = ROOT.parent / "data/sources/contributions/store/captures"
QUESTS = ROOT.parent / "data/build/game-data/quests"
MASTER_LISTS = ROOT.parent / "data/build/webapp/master"
DECK = {"userCardIdList": ["c1"], "userKnightmareFrameIdList": ["k1"]}


def stage(quest_id: int, required: int | None) -> Json:
  return {
    **QUEST,
    "questId": quest_id,
    "questType": "EXPEDITION",
    "areaId": 1,
    "usedAtp": 0,
    "playerExp": 0,
    "uniqueQuestDropRewardList": [],
    "requiredQuestId": required,
  }


def area(open_from: datetime, open_to: datetime) -> Json:
  return {
    "areaId": 1,
    "name": "EASY",
    "schedule": {
      "startDate": open_from.isoformat(),
      "closeDate": open_to.isoformat(),
    },
  }


def reward(quest_id: int, num: int, code: str, item_num: int) -> Json:
  return {
    "questId": quest_id,
    "num": num,
    "presentType": "ITEM",
    "genericCode": code,
    "itemNum": item_num,
  }


def hp_status(hp: int) -> Json:
  return {
    "pilotStatusData": [
      {
        "userPilotId": "c1",
        "userKnightmareId": "k1",
        "hp": hp,
        "hpOfDefault": 100,
        "hpOfPassiveRise": 150,
      }
    ],
    "knightmareStatusData": [{"userKnightmareId": "k1", "kmfSkillPoint": 540}],
  }


class ExpeditionTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.saved = quests.DATA, battles.DATA
    now = datetime.now(JAPAN)
    expedition.AREAS[1] = area(now - timedelta(days=1), now + timedelta(days=1))
    expedition.REWARDS.update(
      {
        1001: [reward(1001, 1, "EXPEDITION_MEDAL", 5)],
        1002: [
          reward(1002, 1, "EXPEDITION_MEDAL", 45),
          reward(1002, 2, "SKIP_TRAINING", 1),
        ],
      }
    )
    quests.DATA = QuestData(
      quests={1001: stage(1001, None), 1002: stage(1002, 1001)}, chapters={}
    )
    battles.DATA = BattleData(
      quests={1001: QUEST_DATA, 1002: QUEST_DATA},
      affiliations=[],
      master=MASTER,
      levels=LEVELS,
    )
    actions.apply(self.store, self.user, self.fill)

  def tearDown(self) -> None:
    quests.DATA, battles.DATA = self.saved
    expedition.AREAS.clear()
    expedition.REWARDS.clear()
    self.tmp.cleanup()

  def fill(self, act: Action) -> None:
    BattlesTest.fill(self, act)  # pyright: ignore[reportArgumentType]
    act.update("gameUser", maxSortieCount=1, sortieCount=0, sortieStartedAt="")
    act.put(
      "userDeckList",
      {
        "deckType": "EXPEDITION",
        "userCardId1": "c1",
        "userKnightmareFrameId1": "k1",
      },
    )
    expedition.refresh(act)

  def run_action(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def rows(self, model: str) -> dict[Any, Json]:
    key = actions.KEYS[model]
    return {
      r[key]: r for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def statuses(self) -> dict[int, str]:
    return {
      q: r["questStatus"]
      for q, r in self.rows("userQuestList").items()
      if q in (1001, 1002)
    }

  def fight(self, quest_id: int, hp: int = 80) -> Json:
    started = self.run_action(
      "battle/start",
      {"questId": quest_id, "deckType": "EXPEDITION", **DECK},
    )
    return self.run_action(
      "battle/end",
      {
        "userQuestResultId": started["userQuestResultId"],
        "battleResult": {
          "result": "WIN",
          "clearRank": "INVALID",
          "dropIdList": [],
          "expeditionData": hp_status(hp),
          "battleResultDetailData": {"maxDamage": 0},
        },
      },
    )

  def sortie(self) -> Json:
    return self.run_action("expedition/area/start", {"areaId": 1})

  def test_an_open_area_comes_with_its_stages_not_played(self) -> None:
    self.assertEqual(
      self.rows("userExpeditionAreaList")[1]["expeditionAreaStatus"], "OPENED"
    )
    self.assertEqual(self.statuses(), {1001: "NOT_PLAYED", 1002: "NOT_PLAYED"})

  def test_a_closed_area_is_not_offered(self) -> None:
    now = datetime.now(JAPAN)
    expedition.AREAS[1] = area(now - timedelta(days=9), now - timedelta(days=2))
    store = Store(Path(self.tmp.name) / "other")
    user = store.create_user(viewer_id="2", tutorial_id=None)
    actions.apply(store, user, expedition.refresh)
    self.assertEqual(
      store.load_rows(user["snsUserId"], "userExpeditionAreaList"), []
    )

  def test_the_sortie_costs_one_of_the_days_and_opens_the_first_stage(
    self,
  ) -> None:
    answer = self.sortie()
    self.assertEqual(answer["gameUser"]["sortieCount"], 1)
    self.assertEqual(
      answer["userExpeditionAreaList"][0]["expeditionAreaStatus"], "SORTIE"
    )
    self.assertEqual(
      answer["userExpeditionAreaList"][0]["area"]["name"], "EASY"
    )
    self.assertEqual(self.statuses()[1001], "OPENED")

  def test_a_second_sortie_the_same_day_is_refused(self) -> None:
    self.sortie()
    self.run_action("expedition/area/return", {"areaId": 1})
    with self.assertRaises(ActionError):
      self.sortie()

  def test_a_stage_can_only_be_fought_while_the_area_is_out(self) -> None:
    with self.assertRaises(ActionError):
      self.fight(1001)

  def test_a_won_stage_pays_keeps_the_hp_and_opens_the_next(self) -> None:
    self.sortie()
    answer = self.fight(1001, hp=80)
    items = {r["itemId"]: r["quantity"] for r in answer["userItemList"]}
    self.assertEqual(items["EXPEDITION_MEDAL"], 5)
    self.assertEqual(self.statuses(), {1001: "CLEARED", 1002: "OPENED"})
    card = self.rows("userCardList")["c1"]
    self.assertEqual(
      (
        card["expeditionHp"],
        card["expeditionHpOfDefault"],
        card["expeditionDeadFlg"],
      ),
      (80, 100, False),
    )
    self.assertEqual(
      self.rows("userKnightmareFrameList")["k1"]["skillPoint"], 540
    )
    # The next stage starts from the carried HP.
    started = self.run_action(
      "battle/start",
      {"questId": 1002, "deckType": "EXPEDITION", **DECK},
    )
    status = started["battle"]["playerData"]["expeditionData"]
    self.assertEqual(status["pilotStatusData"][0]["hp"], 80)
    self.assertEqual(status["knightmareStatusData"][0]["kmfSkillPoint"], 540)

  def test_a_pilot_without_hp_left_is_dead(self) -> None:
    self.sortie()
    self.fight(1001, hp=0)
    self.assertTrue(self.rows("userCardList")["c1"]["expeditionDeadFlg"])

  def test_the_last_stage_clears_the_area(self) -> None:
    self.sortie()
    self.fight(1001)
    answer = self.fight(1002)
    self.assertEqual(
      self.rows("userExpeditionAreaList")[1]["expeditionAreaStatus"], "CLEAR"
    )
    self.assertEqual(self.statuses(), {1001: "NOT_PLAYED", 1002: "NOT_PLAYED"})
    self.assertNotIn("expeditionHp", self.rows("userCardList")["c1"])
    self.assertEqual(
      [d["deckType"] for d in answer["deleted"]["userDeckList"]], ["EXPEDITION"]
    )

  def test_return_throws_the_run_away_and_gives_no_sortie_back(self) -> None:
    self.sortie()
    self.fight(1001)
    answer = self.run_action("expedition/area/return", {"areaId": 1})
    self.assertEqual(
      answer["userExpeditionAreaList"][0]["expeditionAreaStatus"], "RETURN"
    )
    self.assertEqual(self.statuses(), {1001: "NOT_PLAYED", 1002: "NOT_PLAYED"})
    self.assertNotIn("expeditionHp", self.rows("userCardList")["c1"])
    self.assertEqual(
      [d["deckType"] for d in answer["deleted"]["userDeckList"]], ["EXPEDITION"]
    )
    game_user = self.store.load_object(self.user["snsUserId"], "gameUser")
    self.assertEqual((game_user or {})["sortieCount"], 1)
    # The sortie of the day is used up; the area needs a new one.
    with self.assertRaises(ActionError):
      self.sortie()

  def test_return_needs_an_area_that_is_out(self) -> None:
    with self.assertRaises(ActionError):
      self.run_action("expedition/area/return", {"areaId": 1})

  def test_skip_needs_an_area_cleared_before(self) -> None:
    with self.assertRaises(ActionError):
      self.run_action("expedition/area/skip", {"areaId": 1})

  def clear_once(self) -> None:
    """The area was cleared before (clearedAt) and is out for a new run."""
    self.sortie()
    self.fight(1001)
    self.fight(1002)

    def new_run(act: Action) -> None:
      game_user = act.get("gameUser") or {}
      act.update("gameUser", **{**game_user, "sortieCount": 0})

    actions.apply(self.store, self.user, new_run)
    self.sortie()

  def medals(self) -> int:
    return self.rows("userItemList")["EXPEDITION_MEDAL"]["quantity"]

  def test_skip_pays_the_last_stage_and_clears_the_area(self) -> None:
    self.clear_once()
    before = self.medals()
    answer = self.run_action("expedition/area/skip", {"areaId": 1})
    self.assertEqual(
      answer["questPayedRewardInfoList"],
      [
        {
          "questId": 1002,
          "presentType": "ITEM",
          "itemId": "EXPEDITION_MEDAL",
          "quantity": 45,
        },
        {
          "questId": 1002,
          "presentType": "ITEM",
          "itemId": "SKIP_TRAINING",
          "quantity": 1,
        },
      ],
    )
    self.assertEqual(self.medals(), before + 45)
    self.assertEqual(
      self.rows("userExpeditionAreaList")[1]["expeditionAreaStatus"], "CLEAR"
    )

  def test_skip_all_pays_every_stage_not_cleared_in_the_run(self) -> None:
    self.clear_once()
    self.fight(1001)
    before = self.medals()
    answer = self.run_action("expedition/area/skipAll", {"areaId": 1})
    self.assertEqual(
      [(r["questId"], r["itemId"]) for r in answer["questPayedRewardInfoList"]],
      [(1002, "EXPEDITION_MEDAL"), (1002, "SKIP_TRAINING")],
    )
    self.assertEqual(self.medals(), before + 45)
    self.assertEqual(self.statuses(), {1001: "NOT_PLAYED", 1002: "NOT_PLAYED"})
    self.assertEqual(
      self.rows("userExpeditionAreaList")[1]["expeditionAreaStatus"], "CLEAR"
    )

  def test_skip_all_without_a_stage_cleared_pays_them_all(self) -> None:
    self.clear_once()
    answer = self.run_action("expedition/area/skipAll", {"areaId": 1})
    self.assertEqual(
      sorted({r["questId"] for r in answer["questPayedRewardInfoList"]}),
      [1001, 1002],
    )


class CapturedSkipTest(unittest.TestCase):
  """The skip of area 188 (capture FinalExpeditionExtra, 2026-12-06)."""

  def setUp(self) -> None:
    files = sorted(
      CAPTURE.glob(
        "FinalExpeditionExtra-*/24_expedition_area_skip.response.json"
      )
    )
    if not files or not (QUESTS / "expedition_areas.json").is_file():
      self.skipTest("the capture or the expedition data is missing")
    self.captured: Json = json.loads(files[0].read_text("utf-8"))
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.saved = quests.DATA
    quests.configure(QUESTS)
    expedition.configure(QUESTS, MASTER_LISTS)

  def tearDown(self) -> None:
    quests.DATA = self.saved
    expedition.AREAS.clear()
    expedition.REWARDS.clear()
    self.tmp.cleanup()

  def test_the_answer_matches_the_captured_one(self) -> None:
    def fill(act: Action) -> None:
      act.put(
        "userExpeditionAreaList",
        {
          "areaId": 188,
          "expeditionAreaStatus": "SORTIE",
          "startedAt": "2026-10-12T01:00:42+09:00",
          "clearedAt": "2026-10-12T02:00:00+09:00",
          "createdAt": "2026-10-07T20:42:20+09:00",
        },
      )
      for q in expedition.stages(188):
        act.put("userQuestList", expedition.stage_row(q["questId"], "then"))
      act.put("userDeckList", {"deckType": "EXPEDITION4", "createdAt": "then"})
      act.put("userDeckList", {"deckType": "EXPEDITION", "createdAt": "then"})

    actions.apply(self.store, self.user, fill)
    answer = actions.run(
      self.store,
      "expedition/area/skip",
      self.user["snsUserId"],
      {"areaId": 188},
    )
    self.assertEqual(
      answer["questPayedRewardInfoList"],
      self.captured["questPayedRewardInfoList"],
    )
    area_row = answer["userExpeditionAreaList"][0]
    self.assertEqual(
      area_row["area"], self.captured["userExpeditionAreaList"][0]["area"]
    )
    self.assertEqual(area_row["expeditionAreaStatus"], "CLEAR")
    self.assertEqual(area_row["startedAt"], "2026-10-12T01:00:42+09:00")
    self.assertEqual(
      sorted(q["questId"] for q in answer["userQuestList"]),
      sorted(q["questId"] for q in self.captured["userQuestList"]),
    )
    self.assertEqual(
      {q["questStatus"] for q in answer["userQuestList"]}, {"NOT_PLAYED"}
    )
    self.assertEqual(
      {i["itemId"]: i["quantity"] for i in answer["userItemList"]},
      {"EXPEDITION_MEDAL": 45, "SKIP_QUEST": 5, "SKIP_TRAINING": 1},
    )
    self.assertEqual(
      sorted(d["deckType"] for d in answer["deleted"]["userDeckList"]),
      ["EXPEDITION", "EXPEDITION4"],
    )


if __name__ == "__main__":
  unittest.main()
