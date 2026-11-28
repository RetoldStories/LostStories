"""Quests (docs/46-quests.md): quest and chapter rows, opening quests, story
episodes.

Quest and chapter definitions come from [content] quests, the folder made by
`offline-server prepare quests` (quests.json, chapters.json). Without it no
quests are opened and quest/story/end answers an error.

Rules, from the captures of 2026-11-14 to 16 unless marked:
  a quest opens once its requiredQuestId and its previousOnlyStoryQuestId
    (where set) are cleared and its openDate has passed; it is answered as an
    OPENED row with isNew; only main story and daily quests are
    opened for now (OPENED_TYPES); daily quests open down their tiers (requiredQuestId) and
    stay CLEARED, their limit is in daily.py
  an extra battle whose candidateQuestId is cleared before its requirements
    gets a CANDIDATE row first (shown locked; seen in the cache copy of
    2026-11-17), which becomes OPENED once they are cleared (the createdAt
    kept and isNew set again are guesses)
  quest/story/end clears a story episode (onlyStory); the first time pays its
    rewardOnlyStory as free currency (PRESENTED_MONEY), and the quests it
    opens are answered with it
  a chapter row is made when its first quest opens, and user.partId and
    chapterId follow the furthest main story chapter, by chapterId (both
    inferred; chapterNo is not always a number: chapter 56 is 追)
Quest rows are opened when a page reads userQuestList, as training rooms
are. Rows are stored without the quest and chapter objects; those are added
when the rows are answered (actions.VIEWS), so a new quests.json shows at
once and the account file stays small.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from offline_server import actions
from offline_server.actions import Action, ActionError, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json

# Quest types whose quests are opened (the others come with their screens).
OPENED_TYPES = {"MAIN", "DAILY"}
FREE_MONEY = "PRESENTED_MONEY"
OPENED = "OPENED"
# Shown but locked: an extra battle whose candidateQuestId is cleared but
# not yet its requirements.
CANDIDATE = "CANDIDATE"
# Fields of a quest that must be cleared before it opens.
REQUIRED = ("requiredQuestId", "previousOnlyStoryQuestId")


@dataclass
class QuestData:
  quests: dict[int, Json]
  chapters: dict[int, Json]


DATA: QuestData | None = None


def configure(folder: Path | None) -> None:
  """Load the quest and chapter definitions; None turns quests off."""
  global DATA
  if folder is None or not (Path(folder) / "quests.json").is_file():
    DATA = None
    return

  def load(name: str) -> dict[int, Json]:
    path = Path(folder) / name
    if not path.is_file():
      return {}
    raw: Json = json.loads(path.read_text(encoding="utf-8"))
    return {int(k): v for k, v in raw.items()}

  DATA = QuestData(quests=load("quests.json"), chapters=load("chapters.json"))


def enabled() -> bool:
  return DATA is not None


def data() -> QuestData:
  if DATA is None:
    raise ActionError("エラー", "クエストは準備中です。")
  return DATA


# Opening -------------------------------------------------------------------


def required(quest: Json) -> list[int]:
  return [quest[k] for k in REQUIRED if quest.get(k)]


def due(quest: Json, cleared: set[int], at: datetime) -> str | None:
  """The status the quest is due for (OPENED, CANDIDATE), or None."""
  if quest["questType"] not in OPENED_TYPES:
    return None
  open_date = quest.get("openDate")
  if open_date and datetime.fromisoformat(open_date) > at:
    return None
  if all(q in cleared for q in required(quest)):
    return OPENED
  if quest.get("candidateQuestId") in cleared:
    return CANDIDATE
  return None


def cleared_with_requirements(quest_id: int) -> list[int]:
  """quest_id and every quest it needs, directly or not: the quests a
  player who has cleared quest_id has cleared."""
  quests = data().quests
  seen: list[int] = []
  todo = [quest_id]
  while todo:
    q = todo.pop()
    if q in seen:
      continue
    seen.append(q)
    todo.extend(required(quests.get(q, {})))
  return sorted(seen)


def new_row(quest_id: int, created: str, status: str = OPENED) -> Json:
  return {
    "questId": quest_id,
    "questStatus": status,
    "bestQuestRank": "NONE",
    "createdAt": created,
    "isNew": True,
  }


def cleared_row(quest_id: int, at: str) -> Json:
  return {
    "questId": quest_id,
    "questStatus": "CLEARED",
    "bestQuestRank": "NONE",
    "clearedAt": at,
    "createdAt": at,
  }


def refresh(act: Action) -> None:
  """Open the quests that are due and make their chapter rows."""
  if DATA is None:
    return
  rows = {r["questId"]: r for r in act.list("userQuestList")}
  cleared = {q for q, r in rows.items() if r["questStatus"] == "CLEARED"}
  at = datetime.now(JAPAN)
  created = now()
  for quest_id, quest in DATA.quests.items():
    row = rows.get(quest_id)
    if row is not None and row["questStatus"] != CANDIDATE:
      continue
    status = due(quest, cleared, at)
    if status is None or (row is not None and status == CANDIDATE):
      continue
    # A candidate that opens keeps its createdAt and is new again (a guess).
    rows[quest_id] = new_row(
      quest_id, row["createdAt"] if row else created, status
    )
    act.put("userQuestList", rows[quest_id])
  open_chapters(act, rows, created)


def open_chapters(act: Action, rows: dict[int, Json], created: str) -> None:
  chapters = data().chapters
  ids = {data().quests.get(q, {}).get("chapterId") for q in rows} - {None}
  have = {r["chapterId"] for r in act.list("userChapterList")}
  for chapter_id in sorted(c for c in ids if c in chapters and c not in have):
    act.put(
      "userChapterList",
      {"chapterId": chapter_id, "createdAt": created, "maxDamage": 0},
    )
  main = [
    chapters[c]
    for c in ids
    if c in chapters and chapters[c]["chapterType"] == "MAIN"
  ]
  if not main:
    return
  # chapterId follows the story; chapterNo is not always a number (追).
  furthest = max(main, key=lambda c: c["chapterId"])
  user = act.get("user") or {}
  if (user.get("partId"), user.get("chapterId")) != (
    furthest["partId"],
    furthest["chapterId"],
  ):
    act.update(
      "user", partId=furthest["partId"], chapterId=furthest["chapterId"]
    )


# Answers -------------------------------------------------------------------


def quest_view(row: Json) -> Json | None:
  """The row as the client gets it, with its quest object after questId;
  None (left out) for a quest we have no definition of: the client reads
  the quest object without checks."""
  quest = DATA.quests.get(row["questId"]) if DATA else None
  if quest is None:
    return None
  return {"questId": row["questId"], "quest": quest, **row}


def chapter_view(row: Json) -> Json | None:
  chapter = DATA.chapters.get(row["chapterId"]) if DATA else None
  if chapter is None:
    return None
  return {"chapter": chapter, **row}


actions.VIEWS["userQuestList"] = quest_view
actions.VIEWS["userChapterList"] = chapter_view


# Story episodes -------------------------------------------------------------


@action("quest/story/end")
def story_end(act: Action, body: Body) -> None:
  quest_id = as_json(body).get("questId")
  if not isinstance(quest_id, int):
    quest_id = 0
  quest = data().quests.get(quest_id)
  row = act.find("userQuestList", quest_id)
  if (
    quest is None
    or row is None
    or row["questStatus"] == CANDIDATE
    or not quest.get("onlyStory")
  ):
    raise ActionError("エラー", "このストーリーは見られません。")
  if row["questStatus"] == "CLEARED":
    return
  at = now()
  done = cleared_row(row["questId"], at)
  done["createdAt"] = row["createdAt"]
  act.put("userQuestList", done)
  reward = quest.get("rewardOnlyStory") or 0
  if reward:
    money = act.find("userItemList", FREE_MONEY) or {
      "itemId": FREE_MONEY,
      "environmentId": "COMMON",
      "quantity": 0,
      "total": 0,
      "createdAt": at,
    }
    money["quantity"] += reward
    act.put("userItemList", money)
  refresh(act)
