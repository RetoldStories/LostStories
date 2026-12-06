"""Step expeditions: the expedition area definitions the server embedded in its
answers (game data only).

Every row of `userExpeditionAreaList` carries the full `area` object (name,
comment, schedule, event). Only those objects are kept, never the account's
state around them (status, startedAt, clearedAt). Sources: the cache copies
and the split captures (<folder>/*.response.json). Where two sources have one
area, the object with more fields wins, then the later source.
Writes <out>/expedition_areas.json ({areaId: area}).
"""

import json
from pathlib import Path
from typing import Any, cast

from offline_server.prepare.webcache import Cache, decode
from offline_server.wire import Json


def collect(answer: Any, found: dict[int, Json]) -> None:
  """Add the areas of one answer."""
  if not isinstance(answer, dict):
    return
  rows = cast(Json, answer).get("userExpeditionAreaList")
  for row in cast(list[Json], rows) if isinstance(rows, list) else []:
    area = cast(Json | None, row.get("area"))
    if not area or "areaId" not in area:
      continue
    if len(area) >= len(found.get(area["areaId"], {})):
      found[area["areaId"]] = area


def main(out: Path, copies: list[Path], captures: list[Path]) -> None:
  """captures: folders of split captures, each read without subfolders."""
  found: dict[int, Json] = {}
  for folder in copies:
    cache = Cache(folder)
    for url, _, sizes, addrs in cache.entries():
      if "/api/" not in url:
        continue
      try:
        collect(json.loads(decode(cache.read(addrs[1], sizes[1]))), found)
      except (OSError, ValueError):
        continue
  for folder in captures:
    for path in sorted(folder.glob("*.response.json")):
      try:
        collect(json.loads(path.read_text("utf-8")), found)
      except (OSError, ValueError):
        continue
  out.mkdir(parents=True, exist_ok=True)
  with open(out / "expedition_areas.json", "w", encoding="utf-8") as file:
    json.dump(dict(sorted(found.items())), file, ensure_ascii=False)
  print(f"  areas {len(found)}")
