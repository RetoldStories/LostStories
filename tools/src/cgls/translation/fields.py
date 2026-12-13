"""List the JSON fields of every story command found in the extracted story JSON.

Command: cgls translation fields
Reads every .json file under <story json dir> (default data/research/game/story/json). A command file is a
JSON object of groups, each group a list of one-key objects {commandName: {fields}}. For every
command name the script records every field path (arrays shown as [], nested keys joined with
dots), the JSON types seen, how often the field occurs, and how often a string value contains
Japanese (kana or kanji). Writes only names and counts, never the text itself.
Output columns: kind, command, field, types, count, japanese.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

# Per field: [value types, count, values with Japanese text]
type FieldStats = list[Any]

JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿]")


def walk(value: Any, path: list[str], found: dict[str, FieldStats]) -> None:
    if isinstance(value, dict):
        obj = cast(dict[str, Any], value)
        for key, sub in obj.items():
            walk(sub, path + [key], found)
    elif isinstance(value, list):
        items = cast(list[Any], value)
        for sub in items:
            walk(sub, path + ["[]"], found)
    else:
        name = ".".join(path).replace(".[]", "[]")
        kind = type(value).__name__
        found[name][0].add(kind)
        found[name][1] += 1
        if isinstance(value, str) and JAPANESE.search(value):
            found[name][2] += 1


def command_items(data: Any) -> Iterator[tuple[str, Any]]:
    """Yield (command name, body) for the one-key objects inside the groups of a command file."""
    if not isinstance(data, dict):
        return
    groups = cast(dict[str, Any], data)
    for group in groups.values():
        if not isinstance(group, list):
            continue
        items = cast(list[Any], group)
        for item in items:
            if not isinstance(item, dict):
                continue
            command = cast(dict[str, Any], item)
            if len(command) == 1:
                yield next(iter(command.items()))


def main(root: Path, out: Path) -> None:
    def new_field() -> FieldStats:
        return [set[str](), 0, 0]

    def new_command() -> defaultdict[str, FieldStats]:
        return defaultdict(new_field)

    stats: defaultdict[tuple[str, str], defaultdict[str, FieldStats]] = defaultdict(new_command)
    occurrences: Counter[tuple[str, str]] = Counter()
    files: Counter[str] = Counter()
    for path in sorted(Path(root).rglob("*.json")):
        try:
            data: Any = json.loads(path.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError):
            continue
        parts = path.relative_to(root).parts
        top = parts[0]
        kind = parts[1] if len(parts) > 2 and top == "json_assets_json" else top
        seen = False
        for name, body in command_items(data):
            seen = True
            occurrences[(kind, name)] += 1
            if isinstance(body, (dict, list)):
                walk(body, [], stats[(kind, name)])
            else:
                stats[(kind, name)][""][0].add(type(body).__name__)
                stats[(kind, name)][""][1] += 1
        if seen:
            files[kind] += 1
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["kind", "command", "uses", "field", "types", "count", "japanese"])
        for (kind, name), fields in sorted(stats.items()):
            for field, (types, count, jp) in sorted(fields.items()):
                writer.writerow([kind, name, occurrences[(kind, name)], field, ",".join(sorted(types)), count, jp])
    print("files with commands by kind", dict(files))
    print("distinct (kind, command)", len(stats))
