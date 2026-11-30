"""Step battles: the battle data of the captured quests.

Writes one JSON file ([content] battles) with:
  quests           questId: the questData of a captured battle/start answer
                   (any *.response.json under the capture folders with a
                   battle object; the last one seen per quest wins), with
                   the dropIds of the run removed: the server rolls its own
  affiliationData  the battle's affiliation list, from the same answers
questData is the same on every run of a quest except for the drops
(verified: 917001 twice, docs/47-battles.md); playerData follows the account
and is not kept. The waves exist only in these answers: no master list or
client file has them, so quests without a captured battle cannot be played
yet.
"""

import json
from pathlib import Path
from typing import Any, cast

from offline_server.wire import Json, as_json, json_list


def without_drops(quest_data: Json) -> Json:
  waves: list[Json] = json_list(quest_data, "waveData")
  clean: list[Json] = []
  for wave in waves:
    events: list[Json] = json_list(wave, "waveEventData")
    clean.append(
      {
        **wave,
        "waveEventData": [
          {k: v for k, v in e.items() if k != "dropId"} for e in events
        ],
      }
    )
  return {**quest_data, "waveData": clean}


def battles(capture_dirs: list[Path]) -> tuple[dict[int, Json], list[Any]]:
  found: dict[int, Json] = {}
  affiliations: list[Any] = []
  for folder in capture_dirs:
    for path in sorted(Path(folder).rglob("*.response.json")):
      try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
      except ValueError:
        continue
      battle = as_json(data).get("battle")
      if not isinstance(battle, dict):
        continue
      quest_data = cast(Json, battle).get("questData")
      if isinstance(quest_data, dict) and "questId" in quest_data:
        quest = cast(Json, quest_data)
        found[quest["questId"]] = without_drops(quest)
        affiliations = cast(Json, battle).get("affiliationData") or affiliations
  return found, affiliations


def main(captures: list[Path], out: Path) -> None:
  found, affiliations = battles(captures)
  if not found:
    raise SystemExit(f"no battle found in {', '.join(map(str, captures))}")
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(
    json.dumps(
      {
        "quests": {str(k): found[k] for k in sorted(found)},
        "affiliationData": affiliations,
      },
      ensure_ascii=False,
    ),
    encoding="utf-8",
  )
  print(f"  {len(found)} quests with battle data: {sorted(found)}")
