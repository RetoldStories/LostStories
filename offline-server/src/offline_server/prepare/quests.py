"""Step quests: the quest and chapter definitions the server embedded in its
answers (game data only).

Every userQuestList row carries a full quest object (map, wave ids, enemy
ids, drops, story), every userChapterList row a chapter object (part, title,
number of stories and battles). Only those objects are kept, never the
account's progress fields around them (questStatus, clearedAt, maxDamage,
...). Sources: the cache copies, the split captures (<folder>/
*.response.json) and the contributed quests. Where two sources have one id,
the object with more fields wins, then the later source; a contributed one
replaces ours only with more fields, since it may be older than ours.
Writes <out>/quests.json (questId -> quest), <out>/quests.tsv (one summary
row per quest) and <out>/chapters.json (chapterId -> chapter).
"""

import json
from pathlib import Path
from typing import Any

from offline_server.prepare.webcache import Cache, collect_objects, decode

SUMMARY = (
  "questId",
  "questType",
  "eventId",
  "areaId",
  "locationId",
  "name",
  "startStoryNo",
  "mapDataNo",
  "fieldId",
  "enemyNum",
  "usedAtp",
  "recommendedStrength",
  "onlyStory",
  "requiredQuestId",
  "openDate",
)

type Found = dict[int, dict[str, Any]]


def write_json(path: Path, found: Found) -> None:
  with open(path, "w", encoding="utf-8") as file:
    json.dump(dict(sorted(found.items())), file, ensure_ascii=False)


def main(
  out: Path,
  copies: list[Path],
  captures: list[Path],
  contributed: Path | None = None,
) -> None:
  """captures: folders of split captures, each read without subfolders."""
  quests: Found = {}
  chapters: Found = {}
  for folder in copies:
    cache = Cache(folder)
    for url, _, sizes, addrs in cache.entries():
      if "/api/" not in url:
        continue
      try:
        answer = json.loads(decode(cache.read(addrs[1], sizes[1])))
      except (OSError, ValueError):
        continue
      collect_objects(answer, quests, chapters)
  for folder in captures:
    for path in sorted(folder.glob("*.response.json")):
      try:
        collect_objects(json.loads(path.read_text("utf-8")), quests, chapters)
      except (OSError, ValueError):
        continue
  if contributed is not None:
    for name, found in (("quests.json", quests), ("chapters.json", chapters)):
      path = contributed / name
      if path.is_file():
        for key, obj in json.loads(path.read_text("utf-8")).items():
          if len(obj) > len(found.get(int(key), {})):
            found[int(key)] = obj
  out.mkdir(parents=True, exist_ok=True)
  ordered = dict(sorted(quests.items()))
  write_json(out / "quests.json", quests)
  write_json(out / "chapters.json", chapters)
  with open(out / "quests.tsv", "w", encoding="utf-8", newline="") as file:
    file.write("\t".join(SUMMARY) + "\twaves\tunique_enemies\n")
    for quest in ordered.values():
      cells = [
        str(quest.get(key, "")).replace("\t", " ").replace("\n", " ")
        for key in SUMMARY
      ]
      cells += [
        str(len(quest.get("waveIds") or [])),
        str(len(quest.get("uniqueEnemyNpcIdList") or [])),
      ]
      file.write("\t".join(cells) + "\n")
  print(f"  quests {len(ordered)}, chapters {len(chapters)}")
