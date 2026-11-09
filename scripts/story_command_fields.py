"""List the JSON fields of every story command found in the extracted story JSON.

Usage: python -I story_command_fields.py <story json dir> <out tsv>
Reads every .json file under <story json dir> (default work/story/json). A command file is a
JSON object of groups, each group a list of one-key objects {commandName: {fields}}. For every
command name the script records every field path (arrays shown as [], nested keys joined with
dots), the JSON types seen, how often the field occurs, and how often a string value contains
Japanese (kana or kanji). Writes only names and counts, never the text itself.
Output columns: kind, command, field, types, count, japanese.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿]")


def walk(value, path, found):
    if isinstance(value, dict):
        for key, sub in value.items():
            walk(sub, path + [key], found)
    elif isinstance(value, list):
        for sub in value:
            walk(sub, path + ["[]"], found)
    else:
        name = ".".join(path).replace(".[]", "[]")
        kind = type(value).__name__
        found[name][0].add(kind)
        found[name][1] += 1
        if isinstance(value, str) and JAPANESE.search(value):
            found[name][2] += 1


def command_items(data):
    """Yield (command name, body) for the one-key objects inside the groups of a command file."""
    if not isinstance(data, dict):
        return
    for group in data.values():
        if not isinstance(group, list):
            continue
        for item in group:
            if isinstance(item, dict) and len(item) == 1:
                yield next(iter(item.items()))


def main(root, out):
    stats = defaultdict(lambda: defaultdict(lambda: [set(), 0, 0]))
    occurrences = Counter()
    files = Counter()
    for path in sorted(Path(root).rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError):
            continue
        parts = path.relative_to(root).parts
        kind = parts[1] if len(parts) > 2 and parts[0] == "json_assets_json" else parts[0]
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


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
