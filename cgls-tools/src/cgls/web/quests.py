"""Collect the quest and chapter definitions the server embedded in its answers (game data only).

Command: cgls quests definitions <out dir> <Cache copy> [...] [--captures <capture folder> ...]
Every userQuestList row carries a full quest object (map, wave ids, enemy ids, drops, story), every
userChapterList row a chapter object (part, title, number of stories and battles). Only those objects
are kept, never the account's progress fields around them (questStatus, clearedAt, maxDamage, ...).
Sources: copies of the web view's Cache folder, and split captures (<folder>/*.response.json, from
cgls capture). Where two sources have one id, the object with more fields wins, then the later source.
Writes <out dir>/quests.json (questId -> quest), <out dir>/quests.tsv (one summary row per quest) and
<out dir>/chapters.json (chapterId -> chapter).
Run it on copies of the Cache folder, not on the live one.
"""
import json
import os
from pathlib import Path
from typing import Any, cast

from cgls.web import cache as w

QUEST_KEYS = ("questId", "questType")
CHAPTER_KEYS = ("chapterId", "chapterType", "chapterNo")
SUMMARY = ("questId", "questType", "eventId", "areaId", "locationId", "name", "startStoryNo", "mapDataNo", "fieldId",
           "enemyNum", "usedAtp", "recommendedStrength", "onlyStory", "requiredQuestId", "openDate")

type Found = dict[int, dict[str, Any]]


def keep(found: Found, key: int, obj: dict[str, Any]) -> None:
    if len(obj) >= len(found.get(key, {})):
        found[key] = obj


def collect(value: Any, quests: Found, chapters: Found) -> None:
    if isinstance(value, dict):
        obj = cast(dict[str, Any], value)
        if all(key in obj for key in QUEST_KEYS):
            keep(quests, obj["questId"], obj)
        if all(key in obj for key in CHAPTER_KEYS):
            keep(chapters, obj["chapterId"], obj)
        for item in obj.values():
            collect(item, quests, chapters)
    elif isinstance(value, list):
        for item in cast(list[Any], value):
            collect(item, quests, chapters)


def write_json(path: str, found: Found) -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(dict(sorted(found.items())), file, ensure_ascii=False)


def main(out: Path, *folders: Path, captures: tuple[Path, ...] = ()) -> None:
    quests: Found = {}
    chapters: Found = {}
    for folder in folders:
        cache = w.Cache(folder)
        for url, _, sizes, addrs in cache.entries():
            if "/api/" not in url:
                continue
            try:
                collect(json.loads(w.decode(cache.read(addrs[1], sizes[1]))), quests, chapters)
            except (OSError, ValueError):
                continue
    for folder in captures:
        for path in sorted(folder.glob("*.response.json")):
            try:
                collect(json.loads(path.read_text("utf-8")), quests, chapters)
            except (OSError, ValueError):
                continue
    os.makedirs(out, exist_ok=True)
    ordered = dict(sorted(quests.items()))
    write_json(os.path.join(out, "quests.json"), quests)
    write_json(os.path.join(out, "chapters.json"), chapters)
    with open(os.path.join(out, "quests.tsv"), "w", encoding="utf-8", newline="") as file:
        file.write("\t".join(SUMMARY) + "\twaves\tunique_enemies\n")
        for quest in ordered.values():
            cells = [str(quest.get(key, "")).replace("\t", " ").replace("\n", " ") for key in SUMMARY]
            cells += [str(len(quest.get("waveIds") or [])), str(len(quest.get("uniqueEnemyNpcIdList") or []))]
            file.write("\t".join(cells) + "\n")
    print("quests", len(ordered), "chapters", len(chapters))
