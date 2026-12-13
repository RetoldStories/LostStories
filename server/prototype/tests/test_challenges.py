"""Tests for the missions (challenges.py): counting, chains, receiving, and a
replay of the capture of 2026-12-06.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import re
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest import mock

from offline_server import actions, cards, challenges, gacha, quests, training
from offline_server.actions import Action, ActionError
from offline_server.store import Store
from offline_server.wire import Json

ROOT = Path(__file__).resolve().parents[3]
TOTAL = challenges.TOTAL


def mission(challenge_id: int, bean: str, count: int, **fields: object) -> Json:
  return {
    "id": challenge_id,
    "bean": bean,
    "count": count,
    "presentType": "ITEM",
    "genericCode": "GOLD",
    "itemNum": 100,
    "rewardComment": f"mission {challenge_id}",
    "displayName": f"name {challenge_id}",
    **fields,
  }


DEFINITIONS: dict[str, dict[int, Json]] = {
  TOTAL: {
    1: mission(1, "CARD_LIMIT_BREAK_TIMES_COUNT", 2),
    2: mission(2, "CARD_LIMIT_BREAK_TIMES_COUNT", 4, requiredChallengeId=1),
    3: mission(3, "CARD_REVISION_COUNT", 1, parameter="1"),
    4: mission(4, "CLEAR_TOTAL_CHALLENGE_COUNT", 2),
    5: mission(5, "QUEST_CLEARED", 1, parameter="101101"),
  }
}


class ChallengesTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    challenges.DEFINITIONS.update(DEFINITIONS)
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

  def tearDown(self) -> None:
    challenges.DEFINITIONS.clear()
    self.tmp.cleanup()

  def update(self, **events: int) -> Json:
    """Run an update as an action would and answer what it changed."""
    holder: Json = {}

    def change(act: Action) -> None:
      challenges.update(act, events)
      holder.update(act.answer())

    actions.apply(self.store, self.user, change)
    return holder

  def rows(self) -> dict[int, Json]:
    return {
      r["challengeId"]: r
      for r in self.store.load_rows(self.user["snsUserId"], TOTAL)
    }

  def test_a_new_account_gets_the_missions_without_a_predecessor(self) -> None:
    self.update()
    self.assertEqual(set(self.rows()), {1, 3, 4, 5})
    self.assertNotIn(2, self.rows())

  def test_a_counter_clears_and_opens_the_next_mission_at_its_count(
    self,
  ) -> None:
    self.update(CARD_LIMIT_BREAK_TIMES_COUNT=1)
    self.assertEqual(self.rows()[1]["clearedCount"], 1)
    answer = self.update(CARD_LIMIT_BREAK_TIMES_COUNT=1)
    self.assertIn("clearedAt", self.rows()[1])
    self.assertEqual(self.rows()[2]["clearedCount"], 2)
    self.assertEqual(
      [(n["title"], n["content"]) for n in answer["floatingNotificationList"]],
      [
        ("トータルミッション達成", "name 1"),
        ("トータルミッション解放", "name 2"),
      ],
    )

  def test_a_counter_stops_at_the_missions_count(self) -> None:
    self.update(CARD_LIMIT_BREAK_TIMES_COUNT=9)
    self.assertEqual(self.rows()[1]["clearedCount"], 2)
    self.assertEqual(self.rows()[2]["clearedCount"], 2)

  def test_answers_carry_the_definition_with_the_changed_rows(self) -> None:
    answer = self.update(CARD_LIMIT_BREAK_TIMES_COUNT=1)
    row = next(r for r in answer[TOTAL] if r["challengeId"] == 1)
    self.assertEqual(row["challenge"]["bean"], "CARD_LIMIT_BREAK_TIMES_COUNT")
    self.assertEqual(self.update().get(TOTAL), None)

  def test_a_state_bean_measures_the_account_and_the_meta_bean_follows(
    self,
  ) -> None:
    def pilot(act: Action) -> None:
      act.put(
        "userCardList",
        {
          "userCardId": "P",
          "cardId": 1,
          "level": 1,
          "revision": 1,
          "bondsLevel": 1,
        },
      )

    actions.apply(self.store, self.user, pilot)
    self.update(CARD_LIMIT_BREAK_TIMES_COUNT=2)
    self.assertIn("clearedAt", self.rows()[3])
    self.assertEqual(self.rows()[4]["clearedCount"], 2)
    self.assertIn("clearedAt", self.rows()[4])

  def receive(self, name: str, **body: object) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def test_receiving_pays_once_and_lists_the_present(self) -> None:
    self.update(CARD_LIMIT_BREAK_TIMES_COUNT=2)
    answer = self.receive("challenge/total/receive", challengeId=1)
    self.assertEqual(
      [(r["itemId"], r["quantity"]) for r in answer["results"]], [("GOLD", 100)]
    )
    self.assertEqual(answer["userItemList"][0]["quantity"], 100)
    self.assertIn("receivedAt", self.rows()[1])
    with self.assertRaises(ActionError):
      self.receive("challenge/total/receive", challengeId=1)
    with self.assertRaises(ActionError):
      self.receive("challenge/total/receive", challengeId=2)

  def test_receive_all_pays_every_cleared_mission(self) -> None:
    self.update(CARD_LIMIT_BREAK_TIMES_COUNT=2)
    self.assertEqual(len(self.receive("challenge/receive/all")["results"]), 1)
    self.assertEqual(self.receive("challenge/receive/all")["results"], [])


DAILY = challenges.DAILY
WEEKLY = challenges.WEEKLY
LIMITED = challenges.LIMITED
SIDE = challenges.SIDE
BEGINNER = challenges.BEGINNER


def quest(quest_id: int, quest_type: str, **fields: object) -> Json:
  return {"questId": quest_id, "questType": quest_type, **fields}


def cleared_quest(quest_id: int, rank: str, stars: int) -> Json:
  return {
    "questId": quest_id,
    "questStatus": "CLEARED",
    "bestQuestRank": rank,
    **{f"clearedMission{i}": i <= stars for i in (1, 2, 3)},
  }


def schedule(start: str, close: str) -> Json:
  return {
    "limitedChallengeGroup": {
      "schedule": {"startDate": start, "closeDate": close}
    }
  }


class ListsTest(unittest.TestCase):
  """The daily, weekly, quest and limited missions (I-070)."""

  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.addCleanup(challenges.DEFINITIONS.clear)
    self.addCleanup(setattr, quests, "DATA", None)
    self.addCleanup(self.tmp.cleanup)

  def define(self, definitions: dict[str, dict[int, Json]]) -> None:
    challenges.DEFINITIONS.update(definitions)

  def update(self, **events: int) -> Json:
    holder: Json = {}

    def change(act: Action) -> None:
      challenges.update(act, events)
      holder.update(act.answer())

    actions.apply(self.store, self.user, change)
    return holder

  def rows(self, model: str) -> dict[int, Json]:
    return {
      r["challengeId"]: r
      for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def fill(self, model: str, *rows: Json) -> None:
    def put(act: Action) -> None:
      for row in rows:
        act.put(model, row)

    actions.apply(self.store, self.user, put)

  def test_the_defeats_of_the_capture_add_up_to_the_goal(self) -> None:
    # battle/74 to 100 of the capture: defeatCount 38, 50, 16, 38, 50 and the
    # daily row of the 150 enemies read 38, 88, 104, 142, 150.
    self.define(
      {
        DAILY: {
          10: mission(10, "DEFEAT_DAILY_COUNT", 50),
          11: mission(11, "DEFEAT_DAILY_COUNT", 150),
        }
      }
    )
    got: list[int] = []
    for defeats in (38, 50, 16, 38, 50):
      self.update(DEFEAT_DAILY_COUNT=defeats)
      got.append(self.rows(DAILY)[11]["clearedCount"])
    self.assertEqual(got, [38, 88, 104, 142, 150])
    self.assertEqual(self.rows(DAILY)[10]["clearedCount"], 50)

  def test_the_daily_list_is_replaced_on_a_new_day(self) -> None:
    self.define({DAILY: {10: mission(10, "DAILY_QUEST_DAILY_COUNT", 3)}})
    self.update(DAILY_QUEST_DAILY_COUNT=2)
    today = challenges.period(DAILY, datetime.now(challenges.JAPAN))
    self.assertEqual(self.rows(DAILY)[10]["period"], today)
    self.assertEqual(self.rows(DAILY)[10]["clearedCount"], 2)
    self.fill(
      DAILY, {"challengeId": 10, "clearedCount": 3, "period": "2000-01-01"}
    )
    answer = self.update(DAILY_QUEST_DAILY_COUNT=1)
    self.assertEqual(self.rows(DAILY)[10]["clearedCount"], 1)
    self.assertEqual(self.rows(DAILY)[10]["period"], today)
    self.assertNotIn("clearedAt", self.rows(DAILY)[10])
    self.assertNotIn("period", answer[DAILY][0])

  def test_the_weekly_list_keeps_the_week_and_ends_on_monday(self) -> None:
    japan = challenges.JAPAN
    for moment, monday in (
      (datetime(2026, 12, 6, 23, 59, 59, tzinfo=japan), "2026-11-30"),
      (datetime(2026, 12, 7, 0, 0, 0, tzinfo=japan), "2026-12-07"),
      (datetime(2026, 12, 6, 15, 30, tzinfo=UTC), "2026-12-07"),
    ):
      self.assertEqual(challenges.period(WEEKLY, moment), monday)
    self.assertEqual(
      challenges.period(DAILY, datetime(2026, 12, 6, 15, 30, tzinfo=UTC)),
      "2026-12-07",
    )
    self.assertIsNone(challenges.period(TOTAL, datetime.now(japan)))
    self.define({WEEKLY: {10: mission(10, "DAILY_QUEST_WEEKLY_COUNT", 9)}})
    week = challenges.period(WEEKLY, datetime.now(japan))
    self.fill(WEEKLY, {"challengeId": 10, "clearedCount": 4, "period": week})
    self.update(DAILY_QUEST_WEEKLY_COUNT=1)
    self.assertEqual(self.rows(WEEKLY)[10]["clearedCount"], 5)

  def test_a_closed_event_is_left_out_and_an_open_one_counts(self) -> None:
    self.define(
      {
        LIMITED: {
          1: mission(
            1,
            "QUEST_CLEARED",
            1,
            parameter="5",
            **schedule(
              "2020-01-01T00:00:00+09:00", "2020-02-01T00:00:00+09:00"
            ),
          ),
          2: mission(
            2,
            "QUEST_CLEARED",
            1,
            parameter="5",
            **schedule(
              "2020-01-01T00:00:00+09:00", "2999-01-01T00:00:00+09:00"
            ),
          ),
          3: mission(
            3,
            "QUEST_CLEARED",
            1,
            parameter="5",
            **schedule(
              "2999-01-01T00:00:00+09:00", "2999-02-01T00:00:00+09:00"
            ),
          ),
        }
      }
    )
    self.update()
    self.assertEqual(set(self.rows(LIMITED)), {2})

  def test_the_quest_beans_measure_the_quest_rows(self) -> None:
    quests.DATA = quests.QuestData(
      quests={
        101: quest(101, "MAIN", chapterId=1),
        102: quest(102, "MAIN", chapterId=1),
        103: quest(103, "MAIN", chapterId=1, onlyStory=True),
        201: quest(201, "SIDE", chapterId=101),
        301: quest(301, "SIDE_CHALLENGE", chapterId=101),
        401: quest(401, "EVENT", eventId=7),
      },
      chapters={},
    )
    self.define(
      {
        TOTAL: {
          1: mission(1, "QUEST_CLEARED", 1, parameter="101"),
          2: mission(2, "QUEST_CLEARED", 1, parameter="102"),
          3: mission(3, "CHAPTER_MISSION_CLEARED", 9, parameter="1"),
          4: mission(4, "CHAPTER_COMPLETE", 1, parameter="1"),
        },
        SIDE: {
          1: mission(1, "CHAPTER_MISSION_CLEARED", 9, parameter="101"),
          2: mission(
            2, "SIDE_CHALLENGE_QUEST_CLEARED_COUNT", 1, parameter="101"
          ),
        },
        LIMITED: {
          1: mission(1, "EITHER_QUEST_CLEARED", 1, parameter="999,401"),
          2: mission(2, "EVENT_MISSION_CLEARED", 9, parameter="7"),
        },
      }
    )
    self.fill(
      "userQuestList",
      cleared_quest(101, "S", 3),
      cleared_quest(102, "A", 2),
      {"questId": 103, "questStatus": "CLEARED", "bestQuestRank": "NONE"},
      cleared_quest(201, "S", 1),
      cleared_quest(301, "B", 1),
      cleared_quest(401, "B", 2),
    )
    self.update()
    total = self.rows(TOTAL)
    self.assertEqual(
      [total[i]["clearedCount"] for i in (1, 2, 3, 4)], [1, 1, 5, 0]
    )
    self.assertEqual(self.rows(SIDE)[1]["clearedCount"], 1)
    self.assertEqual(self.rows(SIDE)[2]["clearedCount"], 1)
    self.assertEqual(self.rows(LIMITED)[1]["clearedCount"], 1)
    self.assertEqual(self.rows(LIMITED)[2]["clearedCount"], 2)
    self.fill("userQuestList", cleared_quest(102, "S", 3))
    self.update()
    self.assertEqual(self.rows(TOTAL)[4]["clearedCount"], 1)
    self.assertEqual(self.rows(TOTAL)[3]["clearedCount"], 6)

  def test_the_login_bean_counts_inside_its_hours_only(self) -> None:
    self.define(
      {
        DAILY: {
          1: mission(1, "DAILY_LOGIN_SPECIFIED_TIME", 1, parameter="0,23"),
          2: mission(2, "DAILY_LOGIN_SPECIFIED_TIME", 1, parameter="25,26"),
          3: mission(3, "CLEAR_DAILY_CHALLENGE_COUNT", 2),
        }
      }
    )
    self.update()
    got = self.rows(DAILY)
    self.assertEqual([got[i]["clearedCount"] for i in (1, 2, 3)], [1, 0, 1])

  def noted_by(self, quest_type: str) -> set[str]:
    """The beans a won battle of this type notes, after 7 enemies."""
    noted: dict[str, int] = {}

    def change(act: Action) -> None:
      challenges.count_clear(act, {"questType": quest_type}, 7)
      noted.update(act.events)

    actions.apply(self.store, self.user, change)
    self.assertEqual(noted["DEFEAT_DAILY_COUNT"], 7)
    return set(noted) - {"DEFEAT_DAILY_COUNT", "DEFEAT_WEEKLY_COUNT"}

  def test_a_won_battle_notes_its_clear_and_defeats(self) -> None:
    self.assertEqual(self.noted_by("MAIN"), {"QUEST_COUNT"})
    self.assertEqual(
      self.noted_by("DAILY"),
      {
        "DAILY_QUEST_COUNT",
        "DAILY_QUEST_DAILY_COUNT",
        "DAILY_QUEST_WEEKLY_COUNT",
      },
    )
    self.assertEqual(
      self.noted_by("CHALLENGE"), {"CHALLENGE_QUEST_WEEKLY_COUNT"}
    )
    self.assertEqual(self.noted_by("EXPEDITION"), {"STAGE_WEEKLY_COUNT"})
    self.assertEqual(self.noted_by("EVENT"), set())

  def test_an_action_that_notes_an_event_counts_it_when_it_ends(self) -> None:
    self.define({BEGINNER: {1: mission(1, "GACHA_COUNT", 10)}})
    actions.HANDLERS["test/pull"] = lambda act, body: act.count(
      "GACHA_COUNT", 10
    )
    self.addCleanup(actions.HANDLERS.pop, "test/pull")
    answer = actions.run(self.store, "test/pull", self.user["snsUserId"], {})
    self.assertEqual(answer[BEGINNER][0]["clearedCount"], 10)
    self.assertIn("clearedAt", self.rows(BEGINNER)[1])


CAPTURE = ROOT.parent / "data/sources/captures/pilot"
CHALLENGES = ROOT.parent / "data/build/game-data/quests"
TRAINING = ROOT.parent / "data/build/game-data/training.json"
MASTER = ROOT.parent / "data/build/webapp/master"


@unittest.skipUnless(
  (CAPTURE / "058_card_enforce_limitBreak.response.json").is_file()
  and (CHALLENGES / "challenges.json").is_file()
  and TRAINING.is_file()
  and MASTER.is_dir(),
  "needs the capture of 2026-12-06 (pilot), challenges.json and the training data",
)
class CapturedMissionsTest(unittest.TestCase):
  """The 40th limit break of the capture clears a total mission, opens the
  next one and is paid when received: our answers equal the real
  ones, against the real definitions."""

  def load(self, name: str) -> Json:
    return json.loads((CAPTURE / name).read_text(encoding="utf-8"))

  def test_replay(self) -> None:
    training.configure(TRAINING, MASTER)
    gacha.configure(MASTER)
    cards.configure(MASTER)
    self.addCleanup(cards.COSTUMES.clear)
    challenges.configure(CHALLENGES)
    self.addCleanup(setattr, training, "DATA", None)
    self.addCleanup(setattr, gacha, "DATA", None)
    self.addCleanup(challenges.DEFINITIONS.clear)
    request = self.load("058_card_enforce_limitBreak.request.json")
    answer = self.load("058_card_enforce_limitBreak.response.json")
    before = {**answer["userCardList"][0], "lbCount": 2}
    with tempfile.TemporaryDirectory() as tmp:
      store = Store(Path(tmp) / "accounts")
      user = store.create_user(viewer_id="1", tutorial_id=None)

      def fill(act: Action) -> None:
        act.put("userCardList", before)
        for item_id, quantity in {
          "GOLD": 715925,
          "LIMIT_BREAK_RANK_4": 30,
        }.items():
          act.put("userItemList", {"itemId": item_id, "quantity": quantity})
        # The mission one limit break before its end, as the capture left it.
        act.put(challenges.TOTAL, {"challengeId": 1104006, "clearedCount": 39})

      actions.apply(store, user, fill)
      got = actions.run(
        store, "card/enforce/limitBreak", user["snsUserId"], request
      )
      for notice in answer["floatingNotificationList"]:
        self.assertIn(notice, got["floatingNotificationList"])
      rows = {r["challengeId"]: r for r in got[challenges.TOTAL]}
      self.assertEqual(rows[1104006]["clearedCount"], 40)
      self.assertIn("clearedAt", rows[1104006])
      self.assertEqual(
        rows[1104006]["challenge"],
        next(
          r["challenge"]
          for r in self.load("057_card_enforce_limitBreak.response.json")[
            "userTotalChallengeList"
          ]
        ),
      )
      want = self.load("062_challenge_receive_all.response.json")
      at = re.sub(r"(\.\d{6})\d+", r"\1", want["currentTime"])
      actions.apply(
        store,
        user,
        lambda act: act.put(
          "userItemList", {"itemId": "EXP_PP", "quantity": 0}
        ),
      )
      with mock.patch.object(challenges, "now", return_value=at):
        # The capture used the all button, with this one mission cleared; a
        # fresh account has more cleared, so the one is received by its id.
        paid = actions.run(
          store,
          "challenge/total/receive",
          user["snsUserId"],
          {"challengeId": 1104006},
        )
      self.assertEqual(
        {r["itemId"]: r["quantity"] for r in paid["userItemList"]},
        {r["itemId"]: r["quantity"] for r in want["userItemList"]},
      )
      keep = (
        "presentType",
        "quantity",
        "itemId",
        "reversePresentDate",
        "expiredAt",
        "presentComment",
        "originType",
        "ttl",
      )
      self.assertEqual(
        [{k: r[k] for k in keep} for r in paid["results"]],
        [{k: r[k] for k in keep} for r in want["results"]],
      )
      row: Any = next(
        r for r in paid[challenges.TOTAL] if r["challengeId"] == 1104006
      )
      self.assertEqual(row["receivedAt"], at)


if __name__ == "__main__":
  unittest.main()
