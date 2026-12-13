"""Tests for the KMF actions (kmf.py): synthetic flows, and replays of the
captures of 2026-12-06 (skipped without them).

Standard library only: hatch run python -m unittest discover tests
"""

import json
import tempfile
import unittest
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from offline_server import actions, challenges, gacha, kmf, seed
from offline_server.actions import Action, ActionError
from offline_server.store import Store
from offline_server.wire import Json


def rules_minutes_ahead(minutes: int) -> str:
  return (datetime.now().astimezone() + timedelta(minutes=minutes)).isoformat()


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT.parent / "data"
CAPTURES = [DATA / "sources/captures", DATA / "sources/contributions/store/captures"]
MASTER = DATA / "build/webapp/master"

FRAME: Json = {
  "knightmareFrameId": 10,
  "knightmareFrameTier": {"needGold": 1000, "needMinutes": 90},
  "knightmareFrameColoringRequest": {"needItemMap": {"BOTTLE": 4, "SPRAY": 1}},
  "disabledColoring": False,
}
PLAIN_FRAME: Json = {
  "knightmareFrameId": 11,
  "knightmareFrameTier": {"needGold": 1, "needMinutes": 1},
  "disabledColoring": True,
}
STEP_1: Json = {
  "needGold": 100,
  "needItemId1": "CHIP",
  "needQuantity1": 5,
  "boostCode1": "ATTACK",
  "boostValue1": "10",
  "boostCode2": "DEFENSE_ALL",
  "boostValue2": "5",
}
STEP_2: Json = {
  "needGold": 200,
  "boostCode1": "KMF_SKILL_LEVEL_UP",
  "boostValue1": "1",
  "boostCode2": "COST",
  "boostValue2": "-1",
}


def part(part_id: int, **fields: Any) -> Json:
  return {
    "knightmareFrameCustomizeId": part_id,
    "knightmareFrameId": 10,
    "attack": 100,
    "defense": 100,
    "cost": 10,
    "blockNum": 0,
    "strength": 100,
    "maxAttack": 200,
    "maxDefense": 200,
    "maxStrength": 200,
    "revisionGroup": {"revision1": STEP_1, "revision2": STEP_2},
    **fields,
  }


PARTS = {
  1: part(1),
  2: part(
    2,
    locked=True,
    knightmareFrameCustomizeUnlock={
      "needGold": 500,
      "needItemId1": "BLUEPRINT",
      "needQuantity1": 3,
      "needItemId2": "CHIP",
      "needQuantity2": 2,
    },
  ),
}


class KmfTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    kmf.FRAMES.update({10: FRAME, 11: PLAIN_FRAME})
    kmf.PARTS.update(PARTS)
    self.saved = dict(challenges.DEFINITIONS)
    actions.apply(self.store, self.user, self.fill)
    kmf_rows = self.rows("userKnightmareFrameList")
    self.kmf_id = next(
      k for k, r in kmf_rows.items() if r["knightmareFrameId"] == 10
    )

  def tearDown(self) -> None:
    kmf.FRAMES.clear()
    kmf.PARTS.clear()
    challenges.DEFINITIONS.clear()
    challenges.DEFINITIONS.update(self.saved)
    self.tmp.cleanup()

  def fill(self, act: Action) -> None:
    for frame in (FRAME, PLAIN_FRAME):
      row = seed.user_kmf(frame, "then")
      act.put("userKnightmareFrameList", row)
      if frame is FRAME:
        for i, p in enumerate(PARTS.values()):
          act.put(
            "userKnightmareFrameCustomizeList",
            seed.user_customize(
              {**p, "locked": p.get("locked", False)},
              row["userKnightmareFrameId"],
              "then",
              i == 0,
            ),
          )
    for item, quantity in (
      ("GOLD", 10_000),
      ("CHIP", 50),
      ("BLUEPRINT", 3),
      ("BOTTLE", 4),
      ("SPRAY", 1),
    ):
      act.put(
        "userItemList",
        {
          "itemId": item,
          "environmentId": "COMMON",
          "quantity": quantity,
          "total": 0,
          "createdAt": "then",
        },
      )
    act.put(
      "userKnightmareFrameKeyList",
      {"knightmareFrameId": 10, "quantity": 1, "createdAt": "then"},
    )

  def run_action(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def rows(self, model: str) -> dict[Any, Json]:
    key = actions.KEYS[model]
    return {
      r[key]: r for r in self.store.load_rows(self.user["snsUserId"], model)
    }

  def item(self, item_id: str) -> int:
    return self.rows("userItemList")[item_id]["quantity"]

  def part_ids(self) -> dict[int, str]:
    return {
      r["knightmareFrameCustomizeId"]: i
      for i, r in self.rows("userKnightmareFrameCustomizeList").items()
    }

  def test_carrying_in_and_out_flips_the_storage_flag(self) -> None:
    body = {"userKnightmareFrameIdList": [self.kmf_id]}
    answer = self.run_action("knightmareFrame/carryIn", body)
    self.assertTrue(answer["userKnightmareFrameList"][0]["isInStorage"])
    answer = self.run_action("knightmareFrame/carryOut", body)
    self.assertFalse(answer["userKnightmareFrameList"][0]["isInStorage"])
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrame/carryIn", {"userKnightmareFrameIdList": ["x"]}
      )

  def test_the_flags_change_one_field_each(self) -> None:
    body = {"userKnightmareFrameId": self.kmf_id}
    for name, field, value in (
      ("addFavorite", "favorite", True),
      ("removeFavorite", "favorite", False),
      ("protect", "protection", True),
      ("unProtect", "protection", False),
    ):
      answer = self.run_action(f"knightmareFrame/{name}", body)
      self.assertEqual(answer["userKnightmareFrameList"][0][field], value)

  def test_dismantling_gives_a_core_and_deletes_the_kmf_and_its_parts(
    self,
  ) -> None:
    answer = self.run_action(
      "knightmareFrame/dismantle", {"userKnightmareFrameIdList": [self.kmf_id]}
    )
    self.assertEqual(answer["userKnightmareFrameKeyList"][0]["quantity"], 2)
    deleted = answer["deleted"]
    self.assertEqual(
      [r["userKnightmareFrameId"] for r in deleted["userKnightmareFrameList"]],
      [self.kmf_id],
    )
    self.assertEqual(len(deleted["userKnightmareFrameCustomizeList"]), 2)
    self.assertNotIn(self.kmf_id, self.rows("userKnightmareFrameList"))
    self.assertEqual(self.rows("userKnightmareFrameCustomizeList"), {})

  def test_a_protected_kmf_is_not_dismantled(self) -> None:
    self.run_action(
      "knightmareFrame/protect", {"userKnightmareFrameId": self.kmf_id}
    )
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrame/dismantle",
        {"userKnightmareFrameIdList": [self.kmf_id]},
      )

  def test_a_development_takes_gold_and_a_core_and_runs_the_tiers_minutes(
    self,
  ) -> None:
    answer = self.run_action(
      "knightmareFrame/development/start",
      {"frameNo": 1, "knightmareFrameId": 10},
    )
    line = answer["userKnightmareFrameDevelopmentList"][0]
    started, ends = (
      datetime.fromisoformat(line[k]) for k in ("startAt", "endAt")
    )
    self.assertEqual((ends - started).total_seconds(), 90 * 60)
    self.assertEqual(self.item("GOLD"), 9_000)
    self.assertEqual(answer["userKnightmareFrameKeyList"][0]["quantity"], 0)
    # No core left, and the line is busy.
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrame/development/start",
        {"frameNo": 1, "knightmareFrameId": 10},
      )

  def test_colouring_takes_the_request_and_sets_the_colour(self) -> None:
    body = {
      "userKnightmareFrameId": self.kmf_id,
      "customColorR": 1,
      "customColorG": 2,
      "customColorB": 255,
    }
    answer = self.run_action("knightmareFrame/color", body)
    row = answer["userKnightmareFrameList"][0]
    self.assertEqual((row["customColorR"], row["customColorB"]), (1, 255))
    self.assertTrue(row["useCustomColor"])
    self.assertEqual((self.item("BOTTLE"), self.item("SPRAY")), (0, 0))
    off = self.run_action(
      "knightmareFrame/notUseColor", {"userKnightmareFrameId": self.kmf_id}
    )
    self.assertFalse(off["userKnightmareFrameList"][0]["useCustomColor"])
    on = self.run_action(
      "knightmareFrame/useColor", {"userKnightmareFrameId": self.kmf_id}
    )
    self.assertTrue(on["userKnightmareFrameList"][0]["useCustomColor"])

  def test_colouring_refuses_bad_colours_and_unpaintable_kmfs(self) -> None:
    other = next(
      k
      for k, r in self.rows("userKnightmareFrameList").items()
      if r["knightmareFrameId"] == 11
    )
    for kmf_id, red in ((self.kmf_id, 256), (other, 1)):
      with self.assertRaises(ActionError):
        self.run_action(
          "knightmareFrame/color",
          {
            "userKnightmareFrameId": kmf_id,
            "customColorR": red,
            "customColorG": 0,
            "customColorB": 0,
          },
        )

  def test_a_locked_part_is_unlocked_for_its_cost_and_cannot_be_selected_before(
    self,
  ) -> None:
    locked = self.part_ids()[2]
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrameCustomize/select",
        {"userKnightmareFrameCustomizeId": locked},
      )
    answer = self.run_action(
      "knightmareFrameCustomize/unlock",
      {"userKnightmareFrameCustomizeId": locked},
    )
    self.assertFalse(answer["userKnightmareFrameCustomizeList"][0]["locked"])
    self.assertEqual(
      (self.item("GOLD"), self.item("BLUEPRINT"), self.item("CHIP")),
      (9_500, 0, 48),
    )
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrameCustomize/unlock",
        {"userKnightmareFrameCustomizeId": locked},
      )

  def test_selecting_a_part_unselects_the_other(self) -> None:
    ids = self.part_ids()
    self.run_action(
      "knightmareFrameCustomize/unlock",
      {"userKnightmareFrameCustomizeId": ids[2]},
    )
    answer = self.run_action(
      "knightmareFrameCustomize/select",
      {"userKnightmareFrameCustomizeId": ids[2]},
    )
    self.assertEqual(
      {
        r["knightmareFrameCustomizeId"]: r["selected"]
        for r in answer["userKnightmareFrameCustomizeList"]
      },
      {1: False, 2: True},
    )

  def test_a_revision_raises_the_part_and_all_parts_and_takes_its_cost(
    self,
  ) -> None:
    ids = self.part_ids()
    answer = self.run_action(
      "knightmareFrameCustomize/enforce/revision",
      {"userKnightmareFrameCustomizeId": ids[1]},
    )
    rows = {
      r["knightmareFrameCustomizeId"]: r
      for r in answer["userKnightmareFrameCustomizeList"]
    }
    # Part 1: ATTACK +10 and DEFENSE_ALL +5; part 2 only the _ALL boost.
    self.assertEqual(
      (rows[1]["attack"], rows[1]["defense"], rows[1]["revision"]),
      (110, 105, 1),
    )
    self.assertEqual(
      (rows[2]["attack"], rows[2]["defense"], rows[2]["revision"]),
      (100, 105, 0),
    )
    self.assertEqual(rows[1]["revisionClass"], 1)
    self.assertEqual((self.item("GOLD"), self.item("CHIP")), (9_900, 45))
    # Strength between the master's start and most: 15 of 200 points grown.
    self.assertEqual(rows[1]["strength"], 108)
    again = self.run_action(
      "knightmareFrameCustomize/enforce/revision",
      {"userKnightmareFrameCustomizeId": ids[1]},
    )
    row = next(
      r
      for r in again["userKnightmareFrameCustomizeList"]
      if r["knightmareFrameCustomizeId"] == 1
    )
    self.assertEqual(
      (row["cost"], row["knightmareFrameSkillLevel"], row["revision"]),
      (9, 2, 2),
    )
    with self.assertRaises(ActionError):
      self.run_action(
        "knightmareFrameCustomize/enforce/revision",
        {"userKnightmareFrameCustomizeId": ids[1]},
      )

  def start_development(self) -> None:
    self.run_action(
      "knightmareFrame/development/start",
      {"frameNo": 1, "knightmareFrameId": 10},
    )

  def finish_line(self, endAt: str) -> None:
    line = self.rows("userKnightmareFrameDevelopmentList")[1]
    actions.apply(
      self.store,
      self.user,
      lambda act: act.put(
        "userKnightmareFrameDevelopmentList", {**line, "endAt": endAt}
      ),
    )

  def test_receiving_adds_the_kmf_with_parts_and_frees_the_line(self) -> None:
    self.start_development()
    with self.assertRaises(ActionError):
      self.run_action("knightmareFrame/development/receive", {"frameNo": 1})
    self.finish_line("2000-01-01T00:00:00+09:00")
    answer = self.run_action(
      "knightmareFrame/development/receive", {"frameNo": 1}
    )
    self.assertTrue(
      answer["userKnightmareFrameDevelopmentList"][0]["receivedAt"]
    )
    owned = [
      r
      for r in self.rows("userKnightmareFrameList").values()
      if r["knightmareFrameId"] == 10
    ]
    self.assertEqual(len(owned), 2)
    self.assertEqual(len(self.rows("userKnightmareFrameCustomizeList")), 4)
    self.assertTrue(
      self.rows("userKnightmareFrameCollectionList")[10]["isArchiveNew"]
    )
    with self.assertRaises(ActionError):
      self.run_action("knightmareFrame/development/receive", {"frameNo": 1})
    # The line is free again, a core luminous is needed first.
    self.run_action(
      "knightmareFrame/dismantle", {"userKnightmareFrameIdList": [self.kmf_id]}
    )
    self.start_development()

  def test_skipping_costs_sakuradite_by_the_quarter_hour_left(self) -> None:
    self.start_development()
    actions.apply(
      self.store,
      self.user,
      lambda act: act.put(
        "userItemList",
        {
          "itemId": "PRESENTED_MONEY",
          "environmentId": "COMMON",
          "quantity": 3,
          "total": 0,
          "createdAt": "then",
        },
      ),
    )
    with self.assertRaises(ActionError):
      self.run_action("knightmareFrame/development/skip", {"frameNo": 1})
    self.finish_line(rules_minutes_ahead(36))
    actions.apply(
      self.store,
      self.user,
      lambda act: act.put(
        "userItemList",
        {
          "itemId": "MONEY",
          "environmentId": "COMMON",
          "quantity": 100,
          "total": 0,
          "createdAt": "then",
        },
      ),
    )
    self.run_action("knightmareFrame/development/skip", {"frameNo": 1})
    # 35 whole minutes left: three quarter hours, 15 stones (3 free ones first).
    self.assertEqual(self.item("PRESENTED_MONEY"), 0)
    self.assertEqual(self.item("MONEY"), 88)
    self.run_action("knightmareFrame/development/receive", {"frameNo": 1})

  def test_core_luminous_converts_to_common_cores(self) -> None:
    self.run_action(
      "knightmareFrame/dismantle", {"userKnightmareFrameIdList": [self.kmf_id]}
    )
    body = {"disassembleList": [{"knightmareFrameId": 10, "num": 2}]}
    answer = self.run_action("knightmareFrameKey/disassemble", body)
    self.assertEqual(answer["userKnightmareFrameKeyList"][0]["quantity"], 0)
    self.assertEqual(self.item("KMF_COMMON_KEY"), 2)
    with self.assertRaises(ActionError):
      self.run_action("knightmareFrameKey/disassemble", body)

  def test_viewing_an_archive_entry_clears_its_new_flag(self) -> None:
    actions.apply(
      self.store,
      self.user,
      lambda act: gacha.note_collection(act, 10, "then"),
    )
    answer = self.run_action(
      "knightmareFrameCollection/archive/view", {"knightmareFrameId": 10}
    )
    self.assertFalse(
      answer["userKnightmareFrameCollectionList"][0]["isArchiveNew"]
    )

  def test_the_kmf_missions_count_unlocks_and_revisions(self) -> None:
    def mission(i: int, bean: str, count: int, **fields: object) -> Json:
      return {
        "id": i,
        "bean": bean,
        "count": count,
        "presentType": "ITEM",
        "genericCode": "GOLD",
        "itemNum": 1,
        "displayName": f"m{i}",
        **fields,
      }

    challenges.DEFINITIONS[challenges.TOTAL] = {
      1: mission(1, "KMF_CUSTOMIZE_REVISION_COUNT", 2),
      2: mission(2, "KMF_CUSTOMIZE_OPEN_COUNT", 1),
      3: mission(3, "KMF_CUSTOMIZE_REVISION_STAGE_COUNT", 1, parameter="1"),
      4: mission(4, "COLLECT_KNIGHTMARE_FRAME", 2),
    }
    ids = self.part_ids()
    self.run_action(
      "knightmareFrameCustomize/unlock",
      {"userKnightmareFrameCustomizeId": ids[2]},
    )
    self.run_action(
      "knightmareFrameCustomize/enforce/revision",
      {"userKnightmareFrameCustomizeId": ids[1]},
    )
    counts = {
      r["challengeId"]: r["clearedCount"]
      for r in self.rows(challenges.TOTAL).values()
    }
    self.assertEqual(counts, {1: 1, 2: 1, 3: 1, 4: 2})


def sequence(path: Path) -> int:
  prefix = path.name.split("_")[0]
  return int(prefix) if prefix.isdigit() else 10**9


class CapturedKmfTest(unittest.TestCase):
  """The captured calls of 2026-12-06 against our answers."""

  def setUp(self) -> None:
    if not (MASTER / "knightmareFrameCustomizeList.json").is_file():
      self.skipTest("the master lists are missing")
    kmf.configure(MASTER)
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

  def tearDown(self) -> None:
    kmf.FRAMES.clear()
    kmf.PARTS.clear()
    self.tmp.cleanup()

  def captured(self, action_name: str) -> list[tuple[Json, Json]]:
    """Every captured (request, response) of an action, in capture order."""
    found: list[tuple[Json, Json]] = []
    for root in CAPTURES:
      for response in sorted(
        root.glob(f"*/*_{action_name}.response.json"),
        key=lambda p: (p.parent, sequence(p)),
      ):
        request = response.with_name(
          response.name.replace("response", "request")
        )
        found.append(
          (
            json.loads(request.read_text("utf-8")),
            json.loads(response.read_text("utf-8")),
          )
        )
    if not found:
      self.skipTest(f"no capture of {action_name}")
    return found

  def run_with(self, fill: Any, name: str, body: Json) -> Json:
    actions.apply(self.store, self.user, fill)
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def test_carrying_in_and_out_answer_the_captured_rows(self) -> None:
    for name, in_storage in (("carryIn", True), ("carryOut", False)):
      for request, response in self.captured(f"knightmareFrame_{name}"):
        expected = response["userKnightmareFrameList"][0]

        def fill(
          act: Action, expected: Json = expected, stored: bool = in_storage
        ) -> None:
          act.put(
            "userKnightmareFrameList",
            {**expected, "isInStorage": not stored},
          )

        answer = self.run_with(fill, f"knightmareFrame/{name}", request)
        self.assertEqual(answer["userKnightmareFrameList"], [expected])

  def test_dismantling_answers_the_captured_key_and_deletions(self) -> None:
    request, response = self.captured("knightmareFrame_dismantle")[0]
    deleted = response["deleted"]
    key = response["userKnightmareFrameKeyList"][0]

    def fill(act: Action) -> None:
      for row in deleted["userKnightmareFrameList"]:
        act.put(
          "userKnightmareFrameList",
          {
            **seed.user_kmf(
              {"knightmareFrameId": key["knightmareFrameId"]}, "t"
            ),
            **row,
          },
        )
      for row in deleted["userKnightmareFrameCustomizeList"]:
        act.put("userKnightmareFrameCustomizeList", row)
      act.put(
        "userKnightmareFrameKeyList", {**key, "quantity": key["quantity"] - 1}
      )

    answer = self.run_with(fill, "knightmareFrame/dismantle", request)
    self.assertEqual(answer["userKnightmareFrameKeyList"], [key])
    self.assertEqual(
      sorted(
        r["userKnightmareFrameCustomizeId"]
        for r in answer["deleted"]["userKnightmareFrameCustomizeList"]
      ),
      sorted(
        r["userKnightmareFrameCustomizeId"]
        for r in deleted["userKnightmareFrameCustomizeList"]
      ),
    )

  def test_a_development_start_answers_the_captured_line(self) -> None:
    request, response = self.captured("knightmareFrame_development_start")[0]
    line = response["userKnightmareFrameDevelopmentList"][0]
    gold = response["userItemList"][0]
    key = response["userKnightmareFrameKeyList"][0]
    tier = kmf.FRAMES[request["knightmareFrameId"]]["knightmareFrameTier"]

    def fill(act: Action) -> None:
      act.put(
        "userItemList",
        {**gold, "quantity": gold["quantity"] + tier["needGold"]},
      )
      act.put(
        "userKnightmareFrameKeyList", {**key, "quantity": key["quantity"] + 1}
      )
      act.put(
        "userKnightmareFrameDevelopmentList",
        {**line, "startAt": "", "endAt": "", "receivedAt": "t"},
      )

    answer = self.run_with(fill, "knightmareFrame/development/start", request)
    self.assertEqual(answer["userItemList"], [gold])
    self.assertEqual(answer["userKnightmareFrameKeyList"], [key])
    got = answer["userKnightmareFrameDevelopmentList"][0]
    minutes = (
      datetime.fromisoformat(line["endAt"])
      - datetime.fromisoformat(line["startAt"])
    ).total_seconds() / 60
    self.assertEqual(
      (
        datetime.fromisoformat(got["endAt"])
        - datetime.fromisoformat(got["startAt"])
      ).total_seconds()
      / 60,
      minutes,
    )
    self.assertEqual(
      (got["frameNo"], got["createdAt"]), (line["frameNo"], line["createdAt"])
    )

  def test_colouring_answers_the_captured_row_and_items(self) -> None:
    for request, response in self.captured("knightmareFrame_color"):
      row = response["userKnightmareFrameList"][0]
      need = kmf.FRAMES[row["knightmareFrameId"]][
        "knightmareFrameColoringRequest"
      ]["needItemMap"]

      def fill(
        act: Action,
        row: Json = row,
        need: Json = need,
        response: Json = response,
      ) -> None:
        act.put(
          "userKnightmareFrameList",
          {k: v for k, v in row.items() if not k.startswith("customColor")}
          | {"useCustomColor": False},
        )
        for item in response["userItemList"]:
          act.put(
            "userItemList",
            {
              **item,
              "quantity": item["quantity"] + need.get(item["itemId"], 0),
            },
          )

      answer = self.run_with(fill, "knightmareFrame/color", request)
      self.assertEqual(answer["userKnightmareFrameList"], [row])
      # The real server lists the dye items in no fixed order.
      self.assertCountEqual(answer["userItemList"], response["userItemList"])
      self.store = Store(Path(self.tmp.name) / f"again{id(request)}")
      self.user = self.store.create_user(viewer_id="2", tutorial_id=None)

  def test_an_unlock_answers_the_captured_row_and_costs(self) -> None:
    request, response = self.captured("knightmareFrameCustomize_unlock")[0]
    row = response["userKnightmareFrameCustomizeList"][0]
    step = kmf.PARTS[row["knightmareFrameCustomizeId"]][
      "knightmareFrameCustomizeUnlock"
    ]
    need = kmf.costs(step, "needGold", "needItemId", "needQuantity")

    def fill(act: Action) -> None:
      act.put("userKnightmareFrameCustomizeList", {**row, "locked": True})
      for item in response["userItemList"]:
        act.put(
          "userItemList",
          {**item, "quantity": item["quantity"] + need.get(item["itemId"], 0)},
        )

    answer = self.run_with(fill, "knightmareFrameCustomize/unlock", request)
    self.assertEqual(answer["userKnightmareFrameCustomizeList"], [row])
    self.assertEqual(
      {i["itemId"]: i["quantity"] for i in answer["userItemList"]},
      {i["itemId"]: i["quantity"] for i in response["userItemList"]},
    )

  def test_revisions_answer_the_captured_stats(self) -> None:
    """Each captured revision, started from the same part one step before:
    the stats, class and skill level are the captured ones (stronger: the
    strength is approximate and only compared loosely)."""
    seen: dict[str, dict[int, Json]] = defaultdict(dict)
    calls = 0
    for request, response in self.captured(
      "knightmareFrameCustomize_enforce_revision"
    ):
      part_id = request["userKnightmareFrameCustomizeId"]
      post = next(
        r
        for r in response["userKnightmareFrameCustomizeList"]
        if r["userKnightmareFrameCustomizeId"] == part_id
      )
      before = seen[part_id].get(post["revision"] - 1)
      seen[part_id][post["revision"]] = post
      if before is None:
        continue
      store = Store(Path(self.tmp.name) / f"rev{calls}")
      user = store.create_user(viewer_id=str(calls), tutorial_id=None)

      def fill(
        act: Action, before: Json = before, revision: int = post["revision"]
      ) -> None:
        act.put("userKnightmareFrameCustomizeList", before)
        for item_id in {
          i
          for s in [
            kmf.PARTS[before["knightmareFrameCustomizeId"]]["revisionGroup"][
              f"revision{revision}"
            ]
          ]
          for i in [s.get(f"needItemId{n}") for n in range(1, 6)]
          if i
        } | {"GOLD"}:
          act.put(
            "userItemList",
            {
              "itemId": item_id,
              "environmentId": "COMMON",
              "quantity": 10**9,
              "total": 0,
              "createdAt": "t",
            },
          )

      actions.apply(store, user, fill)
      answer = actions.run(
        store,
        "knightmareFrameCustomize/enforce/revision",
        user["snsUserId"],
        request,
      )
      got = next(
        r
        for r in answer["userKnightmareFrameCustomizeList"]
        if r["userKnightmareFrameCustomizeId"] == part_id
      )
      fields = (
        "revision",
        "revisionClass",
        "attack",
        "defense",
        "blockNum",
        "knightmareFrameSkillLevel",
      )
      self.assertEqual(
        {f: got[f] for f in fields}, {f: post[f] for f in fields}
      )
      calls += 1
    self.assertGreater(calls, 0)


if __name__ == "__main__":
  unittest.main()
