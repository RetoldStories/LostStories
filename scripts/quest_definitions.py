"""Collect the quest definitions the server embedded in cached page responses (game data only).

Usage: python quest_definitions.py <out dir> <raw Cache folder> [<raw Cache folder> ...]
       (needs webcache_extract.py beside it, brotli comes with the UnityPy venv)
Every userQuestList row carries a full quest object (map, wave ids, enemy ids, drops, story). Only that
quest object is kept, never the account's progress fields around it (questStatus, clearedAt, ...).
Writes <out dir>/quests.json (questId -> quest) and <out dir>/quests.tsv (one summary row per quest).
Run it on copies of the Cache folder, not on the live one.
"""
import json
import os
import sys

import webcache_extract as w

QUEST_KEYS = ("questId", "questType")
SUMMARY = ("questId", "questType", "eventId", "areaId", "locationId", "name", "startStoryNo", "mapDataNo", "fieldId",
           "enemyNum", "usedAtp", "recommendedStrength", "onlyStory", "requiredQuestId", "openDate")


def collect(value, quests):
    if isinstance(value, dict):
        if all(key in value for key in QUEST_KEYS):
            quests[value["questId"]] = value
        for item in value.values():
            collect(item, quests)
    elif isinstance(value, list):
        for item in value:
            collect(item, quests)


def main(out, *folders):
    quests = {}
    for folder in folders:
        cache = w.Cache(folder)
        for url, created, sizes, addrs in cache.entries():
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
