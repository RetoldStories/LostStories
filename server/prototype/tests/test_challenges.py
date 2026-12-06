"""Tests for the missions (challenges.py): counting, chains, receiving, and a
replay of the capture of 2026-12-06.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from offline_server import actions, cards, challenges, gacha, training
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


CAPTURE = ROOT / "local/work/captures/pilot"
CHALLENGES = ROOT / "local/work/server/offline/quests"
TRAINING = ROOT / "local/work/server/offline/training.json"
MASTER = ROOT / "local/work/web/webapp/master"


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
