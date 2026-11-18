"""Tests for quests (quests.py): opening quests, chapter rows, story
episodes, the quest objects in answers.

Standard library only: hatch run python -m unittest discover tests
"""

import tempfile
import unittest
from pathlib import Path

from offline_server import actions, quests, server
from offline_server.actions import ActionError
from offline_server.quests import QuestData
from offline_server.store import Store
from offline_server.wire import Json


def quest(quest_id: int, chapter: int, story: bool, **more: object) -> Json:
  return {
    "questId": quest_id,
    "questType": "MAIN",
    "chapterId": chapter,
    "onlyStory": story,
    **({"rewardOnlyStory": 50} if story else {}),
    **more,
  }


# Chapter 1: story 10, battle 11 after it, story 12 after both; chapter 2:
# battle 20 and story 21. 30 opens in the future, 40 is no main story quest.
QUESTS: dict[int, Json] = {
  q["questId"]: q
  for q in [
    quest(10, 1, True),
    quest(11, 1, False, previousOnlyStoryQuestId=10),
    quest(12, 1, True, requiredQuestId=11, previousOnlyStoryQuestId=10),
    quest(20, 2, False, requiredQuestId=11, previousOnlyStoryQuestId=12),
    quest(21, 2, True, requiredQuestId=20, previousOnlyStoryQuestId=12),
    quest(30, 2, False, openDate="2999-01-01T00:00:00+09:00"),
    quest(40, 1, False, questType="EXPEDITION"),
    # An extra battle: shown once 11 is cleared, playable after 12.
    quest(
      50, 1, False, difficulty="EXTRA", requiredQuestId=12, candidateQuestId=11
    ),
  ]
}
CHAPTERS: dict[int, Json] = {
  c: {"chapterId": c, "chapterType": "MAIN", "chapterNo": str(c), "partId": 1}
  for c in (1, 2)
}
# An extra chapter (the real chapter 56) has no number.
CHAPTERS[2]["chapterNo"] = "追"


class QuestsTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.saved = quests.DATA
    quests.DATA = QuestData(quests=QUESTS, chapters=CHAPTERS)

  def tearDown(self) -> None:
    quests.DATA = self.saved
    self.tmp.cleanup()

  def refresh(self) -> None:
    actions.apply(self.store, self.user, quests.refresh)

  def clear(self, *quest_ids: int) -> None:
    def go(act: actions.Action) -> None:
      for q in quest_ids:
        act.put("userQuestList", quests.cleared_row(q, "then"))

    actions.apply(self.store, self.user, go)

  def story_end(self, quest_id: object) -> Json:
    return actions.run(
      self.store,
      "quest/story/end",
      self.user["snsUserId"],
      {"questId": quest_id},
    )

  def rows(self, model: str) -> dict[int | str, Json]:
    key = actions.KEYS[model]
    return {
      r[key]: r for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def test_registered_by_the_server(self) -> None:
    self.assertIn(quests, server.ACTION_MODULES)
    self.assertTrue(actions.known("quest/story/end"))

  def test_a_new_account_gets_the_first_episode(self) -> None:
    self.refresh()
    rows = self.rows("userQuestList")
    self.assertEqual(list(rows), [10])
    self.assertEqual(
      (rows[10]["questStatus"], rows[10]["isNew"]), ("OPENED", True)
    )
    self.assertNotIn("quest", rows[10])
    self.assertEqual(list(self.rows("userChapterList")), [1])

  def test_a_quest_waits_for_everything_it_needs(self) -> None:
    self.clear(10)
    self.refresh()
    self.assertEqual(set(self.rows("userQuestList")), {10, 11})
    self.clear(11)
    self.refresh()
    self.assertEqual(self.rows("userQuestList")[12]["questStatus"], "OPENED")
    self.clear(12)
    self.refresh()
    self.assertIn(20, self.rows("userQuestList"))
    self.assertNotIn(21, self.rows("userQuestList"))

  def test_an_extra_is_shown_locked_before_it_opens(self) -> None:
    self.clear(10)
    self.refresh()
    self.assertNotIn(50, self.rows("userQuestList"))
    self.clear(11)
    self.refresh()
    candidate = self.rows("userQuestList")[50]
    self.assertEqual(
      (candidate["questStatus"], candidate["isNew"]), ("CANDIDATE", True)
    )
    with self.assertRaises(ActionError):
      self.story_end(50)
    self.clear(12)
    self.refresh()
    opened = self.rows("userQuestList")[50]
    self.assertEqual((opened["questStatus"], opened["isNew"]), ("OPENED", True))
    self.assertEqual(opened["createdAt"], candidate["createdAt"])

  def test_an_extra_opens_directly_when_all_is_cleared(self) -> None:
    self.clear(10, 11, 12)
    self.refresh()
    self.assertEqual(self.rows("userQuestList")[50]["questStatus"], "OPENED")

  def test_cleared_up_to_takes_every_quest_needed(self) -> None:
    self.assertEqual(quests.cleared_with_requirements(21), [10, 11, 12, 20, 21])
    self.assertEqual(quests.cleared_with_requirements(10), [10])

  def test_a_chapter_opens_with_its_first_quest_and_moves_the_user(
    self,
  ) -> None:
    self.clear(10, 11, 12)
    self.refresh()
    self.assertEqual(set(self.rows("userChapterList")), {1, 2})
    user = self.store.find_user(self.user["snsUserId"]) or {}
    self.assertEqual((user["partId"], user["chapterId"]), (1, 2))

  def test_an_episode_clears_pays_and_opens_the_next(self) -> None:
    self.refresh()
    answer = self.story_end(10)
    rows = {r["questId"]: r for r in answer["userQuestList"]}
    self.assertEqual(sorted(rows), [10, 11])
    self.assertEqual(rows[10]["questStatus"], "CLEARED")
    self.assertNotIn("isNew", rows[10])
    self.assertEqual(rows[11]["questStatus"], "OPENED")
    # The answer carries the quest object, right after questId.
    self.assertEqual(rows[11]["quest"], QUESTS[11])
    self.assertEqual(list(rows[10])[:3], ["questId", "quest", "questStatus"])
    self.assertEqual(answer["userItemList"][0]["itemId"], "PRESENTED_MONEY")
    self.assertEqual(answer["userItemList"][0]["quantity"], 50)

  def test_an_episode_pays_only_once(self) -> None:
    self.refresh()
    self.story_end(10)
    self.assertEqual(self.story_end(10), {})
    self.assertEqual(
      self.rows("userItemList")["PRESENTED_MONEY"]["quantity"], 50
    )

  def test_only_open_episodes_can_end(self) -> None:
    self.refresh()
    self.clear(10)
    self.refresh()
    for bad in (11, 12, 999, "10", None):
      with self.subTest(bad=bad), self.assertRaises(ActionError):
        self.story_end(bad)

  def test_rows_without_definitions_are_left_out(self) -> None:
    self.clear(10, 555)
    shown = actions.view(
      "userQuestList",
      self.store.load_rows(self.user["snsUserId"], "userQuestList"),
    )
    self.assertEqual([r["questId"] for r in shown], [10])
    self.refresh()
    chapters = actions.view(
      "userChapterList",
      self.store.load_rows(self.user["snsUserId"], "userChapterList"),
    )
    self.assertEqual(chapters[0]["chapter"], CHAPTERS[1])

  def test_without_data_nothing_opens(self) -> None:
    quests.DATA = None
    self.refresh()
    self.assertEqual(self.rows("userQuestList"), {})
    with self.assertRaises(ActionError):
      self.story_end(10)


if __name__ == "__main__":
  unittest.main()
