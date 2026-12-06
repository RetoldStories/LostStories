"""Step challenges: the mission definitions the server embedded in its answers
(game data only).

Every row of a user*ChallengeList model (userTotalChallengeList, ...) carries
the full `challenge` object of its mission: the bean it counts, the count, the
reward and, for chained missions, `requiredChallengeId`. Only those objects
are kept, never the account's progress around them (clearedCount, clearedAt,
receivedAt). Sources: the cache copies and the split captures
(<folder>/*.response.json). Where two sources have one id, the object with
more fields wins, then the later source. Ids repeat across the lists, so the
definitions are kept by list.
Writes <out>/challenges.json ({model: {challengeId: challenge}}).
"""

import json
from pathlib import Path
from typing import Any, cast

from offline_server.prepare.webcache import Cache, decode
from offline_server.wire import Json

type Found = dict[str, dict[int, Json]]


def collect(answer: Any, found: Found) -> None:
  """Add the missions of one answer."""
  if not isinstance(answer, dict):
    return
  for model, rows in cast(Json, answer).items():
    if not (model.startswith("user") and model.endswith("ChallengeList")):
      continue
    for row in cast(list[Json], rows) if isinstance(rows, list) else []:
      challenge = cast(Json | None, row.get("challenge"))
      if not challenge or "id" not in challenge:
        continue
      known = found.setdefault(model, {}).get(challenge["id"], {})
      if len(challenge) >= len(known):
        found[model][challenge["id"]] = challenge


def main(out: Path, copies: list[Path], captures: list[Path]) -> None:
  """captures: folders of split captures, each read without subfolders."""
  found: Found = {}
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
  ordered = {
    m: dict(sorted(by_id.items())) for m, by_id in sorted(found.items())
  }
  with open(out / "challenges.json", "w", encoding="utf-8") as file:
    json.dump(ordered, file, ensure_ascii=False)
  print("  " + ", ".join(f"{m} {len(by_id)}" for m, by_id in ordered.items()))
