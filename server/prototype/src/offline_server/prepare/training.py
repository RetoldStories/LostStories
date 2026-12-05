"""Step training: game data for training that no master list holds.

Writes one JSON file ([content] training) with:
  rooms     the trainingRoom objects (rewards, bonus levels and their costs,
            open conditions), from captured answers (any *.response.json
            under the capture folders; the last one seen per trainingRoomId
            wins). Only these objects are kept, no account data.
  expArr    card experience per level and rarity (RARE_1 to RARE_4), from
            the web app's CardUtil.js
  growth    stat growth per growthType (NEAR, FAR, HP, DEF), from the same
            file
Both tables exist only in the client code (docs/42-training.md).
"""

import json
import re
from pathlib import Path
from typing import Any, cast


def js_object(src: str, start: int) -> Any:
  """The JS object literal starting at src[start] ('{'), as Python data
  (keys bare, numbers like .5)."""
  depth = 0
  end = start
  for end in range(start, len(src)):
    depth += {"{": 1, "}": -1}.get(src[end], 0)
    if depth == 0:
      break
  text = re.sub(r"([{,])([A-Za-z_]\w*):", r'\1"\2":', src[start : end + 1])
  text = re.sub(r"([:,\[])\.", r"\g<1>0.", text)
  text = re.sub(
    r"(\d+(?:\.\d+)?)e(\d+)", lambda m: str(int(float(m.group(0)))), text
  )
  return json.loads(text)


def card_tables(card_util: Path) -> tuple[dict[str, list[int]], dict[str, Any]]:
  src = Path(card_util).read_text(encoding="utf-8")
  exp: dict[str, list[Any]] = js_object(
    src, src.index("expArr:{") + len("expArr:")
  )
  growth: dict[str, Any] = js_object(
    src, src.rindex("={", 0, src.index("BALANCE_BALANCE:{NEAR")) + 1
  )
  return {k: [int(v) for v in row] for k, row in exp.items()}, growth


def rooms(capture_dirs: list[Path]) -> list[dict[str, Any]]:
  found: dict[int, dict[str, Any]] = {}
  for folder in capture_dirs:
    for path in sorted(Path(folder).rglob("*.response.json")):
      try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
      except ValueError:
        continue
      if not isinstance(data, dict):
        # An answer that is JSON null or a list (seen in contributed captures).
        continue
      rows: list[Any] = cast(dict[str, Any], data).get("userTrainingList") or []
      for row in rows:
        if isinstance(row, dict) and cast(dict[str, Any], row).get(
          "trainingRoom"
        ):
          found[row["trainingRoomId"]] = row["trainingRoom"]
  return [found[k] for k in sorted(found)]


def main(captures: list[Path], card_util: Path, out: Path) -> None:
  exp, growth = card_tables(card_util)
  room_list = rooms(captures)
  if not room_list:
    raise SystemExit(
      f"no trainingRoom found in {', '.join(map(str, captures))}"
    )
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(
    json.dumps(
      {"rooms": room_list, "expArr": exp, "growth": growth},
      ensure_ascii=False,
      indent=1,
    ),
    encoding="utf-8",
  )
  ids = [r["trainingRoomId"] for r in room_list]
  levels = len(next(iter(exp.values())))
  print(
    f"  {len(room_list)} rooms (ids {ids}), expArr {sorted(exp)} x {levels}"
    f" levels, {len(growth)} growth types"
  )
