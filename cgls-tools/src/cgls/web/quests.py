"""Collect the quest definitions the server embedded in cached page responses (game data only).

Command: cgls quests definitions <out dir> <Cache copy> [...]
Every userQuestList row carries a full quest object (map, wave ids, enemy ids, drops, story). Only that
quest object is kept, never the account's progress fields around it (questStatus, clearedAt, ...).
Writes <out dir>/quests.json (questId -> quest) and <out dir>/quests.tsv (one summary row per quest).
Run it on copies of the Cache folder, not on the live one.
"""
import json
import os
from pathlib import Path
from typing import Any, cast

from cgls.web import cache as w

QUEST_KEYS = ("questId", "questType")
SUMMARY = ("questId", "questType", "eventId", "areaId", "locationId", "name", "startStoryNo", "mapDataNo", "fieldId",
           "enemyNum", "usedAtp", "recommendedStrength", "onlyStory", "requiredQuestId", "openDate")


def collect(value: Any, quests: dict[int, dict[str, Any]]) -> None:
    if isinstance(value, dict):
        obj = cast(dict[str, Any], value)
        if all(key in obj for key in QUEST_KEYS):
            quests[obj["questId"]] = obj
        for item in obj.values():
            collect(item, quests)
    elif isinstance(value, list):
        for item in cast(list[Any], value):
            collect(item, quests)


def main(out: Path, *folders: Path) -> None:
    quests: dict[int, dict[str, Any]] = {}
    for folder in folders:
        cache = w.Cache(folder)
        for url, _, sizes, addrs in cache.entries():
            if "/api/" not in url:
                continue
            try:
                collect(json.loads(w.decode(cache.read(addrs[1], sizes[1]))), quests)
            except (OSError, ValueError):
                continue
    os.makedirs(out, exist_ok=True)
    ordered = dict(sorted(quests.items()))
    with open(os.path.join(out, "quests.json"), "w", encoding="utf-8") as file:
        json.dump(ordered, file, ensure_ascii=False)
    with open(os.path.join(out, "quests.tsv"), "w", encoding="utf-8", newline="") as file:
        file.write("\t".join(SUMMARY) + "\twaves\tunique_enemies\n")
        for quest in ordered.values():
            cells = [str(quest.get(key, "")).replace("\t", " ").replace("\n", " ") for key in SUMMARY]
            cells += [str(len(quest.get("waveIds") or [])), str(len(quest.get("uniqueEnemyNpcIdList") or []))]
            file.write("\t".join(cells) + "\n")
    print("quests", len(ordered))
