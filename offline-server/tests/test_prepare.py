"""Tests for offline-server prepare (prepare/) and the model kinds the server
reads from the web app.

Standard library only: hatch run python -m unittest discover tests
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

from offline_server import prepare
from offline_server.config import Config
from offline_server.prepare import lists, webcache
from offline_server.server import model_kinds
from offline_server.wire import Json

# The contributor script, which keeps its own copy of the cache rules.
SCRIPT = (
  Path(__file__).resolve().parents[2]
  / "cgls-tools/src/cgls/contrib/collect_game_data.py"
)


def contributor_script() -> ModuleType:
  spec = importlib.util.spec_from_file_location("collect_game_data", SCRIPT)
  assert spec is not None and spec.loader is not None
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module


@unittest.skipUnless(SCRIPT.is_file(), "cgls-tools is not next to the server")
class SameRulesAsTheContributorScript(unittest.TestCase):
  def test_constants(self) -> None:
    script = contributor_script()
    for name in (
      "HOST",
      "QUEST_KEYS",
      "CHAPTER_KEYS",
      "BLOCK_SIZES",
      "HEADER_SIZE",
    ):
      self.assertEqual(getattr(webcache, name), getattr(script, name), name)
    for name in ("ACCOUNT_DATA", "ACCOUNT_FIELD"):
      ours, theirs = getattr(webcache, name), getattr(script, name)
      self.assertEqual(
        (ours.pattern, ours.flags), (theirs.pattern, theirs.flags)
      )

  def test_collectors_agree(self) -> None:
    script = contributor_script()
    answer = {
      "userQuestList": [
        {"questStatus": "CLEAR", "quest": {"questId": 1, "questType": "MAIN"}},
        {"quest": {"questId": 1, "questType": "MAIN", "name": "more fields"}},
      ],
      "userChapterList": [
        {"chapter": {"chapterId": 5, "chapterType": "MAIN", "chapterNo": 1}}
      ],
    }
    ours: tuple[dict[int, Json], dict[int, Json]] = ({}, {})
    theirs: tuple[dict[int, Json], dict[int, Json]] = ({}, {})
    webcache.collect_objects(answer, *ours)
    script.collect_objects(answer, *theirs)
    self.assertEqual(ours, theirs)
    self.assertEqual(webcache.digest(answer), script.digest(answer))


class ModelKinds(unittest.TestCase):
  def test_from_the_first_web_folder_with_storage_keys(self) -> None:
    with tempfile.TemporaryDirectory() as tmp:
      empty, app = Path(tmp, "empty"), Path(tmp, "app")
      keys = app / "js/common/storageKey.js"
      keys.parent.mkdir(parents=True)
      keys.write_text(
        'e={userCardList:"collection",gameUser:"model",x:"other"}'
      )
      self.assertEqual(
        model_kinds([empty, app]),
        {"userCardList": "collection", "gameUser": "model"},
      )
      with self.assertRaises(SystemExit):
        model_kinds([empty])


class ContributedListEntries(unittest.TestCase):
  def test_gaps_filled_differences_reported(self) -> None:
    with tempfile.TemporaryDirectory() as tmp:
      store, master = Path(tmp, "store"), Path(tmp, "master")
      (store / "lists").mkdir(parents=True)
      master.mkdir()
      ours = [{"eventId": 1, "name": "a"}, {"eventId": 2, "name": "b"}]
      sent = [{"eventId": 2, "name": "B"}, {"eventId": 3, "name": "c"}]
      (master / "eventList.json").write_text(json.dumps(ours))
      (store / "lists/eventList.json").write_text(json.dumps(sent))
      lists.apply(store, master)
      merged = json.loads((master / "eventList.json").read_text())
      self.assertEqual([e["eventId"] for e in merged], [1, 2, 3])
      self.assertEqual(merged[1]["name"], "b")  # ours is kept
      self.assertIn(
        "eventList\teventId\t[2]", (store / "differs.tsv").read_text()
      )


class Steps(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.root = Path(self.tmp.name)

  def tearDown(self) -> None:
    self.tmp.cleanup()

  def config(self) -> Config:
    r = self.root
    return Config.model_validate(
      {
        "content": {
          "web": [str(r / "web")],
          "master": str(r / "master"),
          "quests": str(r / "out/quests"),
          "raw_data": str(r / "raw_data"),
          "filelist": str(r / "out/filelist.json"),
        },
        "prepare": {"captures": [str(r / "captures")]},
      }
    )

  def test_unknown_step_is_refused(self) -> None:
    with self.assertRaises(SystemExit):
      prepare.run(self.config(), ["nonsense"])

  def test_chosen_steps_from_captures_and_raw_data(self) -> None:
    capture = self.root / "captures/battle1"
    capture.mkdir(parents=True)
    quest = {"questId": 7, "questType": "MAIN", "name": "q"}
    (capture / "01_page_QuestTop.response.json").write_text(
      json.dumps({"userQuestList": [{"questStatus": "OPENED", "quest": quest}]})
    )
    info = self.root / "raw_data/movie/a.usm.info"
    info.parent.mkdir(parents=True)
    info.write_text("1;abc;42;movie")
    prepare.run(self.config(), ["quests", "filelist"])
    quests = json.loads((self.root / "out/quests/quests.json").read_text())
    self.assertEqual(quests, {"7": quest})  # without the row's questStatus
    records = json.loads((self.root / "out/filelist.json").read_text())[
      "Records"
    ]
    self.assertEqual(
      records,
      [
        {
          "Type": 1,
          "Path": "movie/a.usm",
          "Hash": "abc",
          "Size": 42,
          "Labels": ["movie"],
        }
      ],
    )


if __name__ == "__main__":
  unittest.main()
