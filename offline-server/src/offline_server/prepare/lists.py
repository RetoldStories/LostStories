"""The game list entries contributors sent, added to our master lists.

cgls contrib merge stores every distinct entry of a list in the
contribution store (lists/<name>.json). This fills gaps and never
overwrites, since a contribution may be older than our data: entries whose
id the master list lacks are added. The id is the first field unique in
the list: <name>Id, id, the first field, or the first two fields together.
Entries that differ from ours under the same id, and entries of lists
without such an id, are listed in <store>/differs.tsv for review.
"""

import json
from pathlib import Path
from typing import Any, cast

from offline_server.prepare.webcache import digest
from offline_server.wire import Json


def load_json(path: Path) -> Any:
  return json.loads(path.read_text(encoding="utf-8"))


def id_fields(name: str, entries: list[Any]) -> tuple[str, ...] | None:
  """The first fields unique across the entries: <name>Id, id, the first
  key, or the first two keys."""
  if not entries or not all(isinstance(e, dict) for e in entries):
    return None
  rows = cast(list[Json], entries)
  keys = list(rows[0])
  candidates: list[tuple[str, ...]] = [(name[:-4] + "Id",), ("id",)]
  candidates += [tuple(keys[:n]) for n in (1, 2) if len(keys) >= n]
  for fields in candidates:
    values = [entry_key(r, fields) for r in rows]
    if all(f in r for r in rows for f in fields) and len(set(values)) == len(
      values
    ):
      return fields
  return None


def entry_key(entry: Json, fields: tuple[str, ...]) -> str:
  return json.dumps([entry.get(f) for f in fields], ensure_ascii=False)


def apply(store: Path, master: Path) -> None:
  """Add the stored list entries the master lists lack."""
  differs: list[str] = []
  for path in sorted((store / "lists").glob("*.json")):
    name = path.stem
    entries: list[Any] = load_json(path)
    target = master / f"{name}.json"
    current: list[Any] = load_json(target) if target.is_file() else []
    fields = id_fields(name, current or entries)
    if fields is None:
      have = {digest(e) for e in current}
      review = [e for e in entries if digest(e) not in have]
      differs += [f"{name}\t(no id)\t{digest(e)}" for e in review]
      print(f"    {name}: no id field, {len(review)} entries left for review")
      continue
    ours = {entry_key(cast(Json, e), fields): e for e in current}
    fresh: list[Any] = []
    for entry in entries:
      key = entry_key(cast(Json, entry), fields)
      if key not in ours:
        ours[key] = entry
        fresh.append(entry)
      elif ours[key] != entry:
        differs.append(f"{name}\t{'+'.join(fields)}\t{key}")
    if fresh:
      target.write_text(
        json.dumps(current + fresh, ensure_ascii=False), encoding="utf-8"
      )
    print(f"    {name}: {len(fresh)} added (by {'+'.join(fields)})")
  if differs:
    rows = "\n".join(sorted(set(differs)))
    report = store / "differs.tsv"
    report.write_text(
      f"list\tid fields\tid\n{rows}\n", encoding="utf-8", newline="\n"
    )
    print(
      f"    {len(set(differs))} entries differ from ours or have no id,"
      f" not applied: {report}"
    )
