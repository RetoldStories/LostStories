"""Export every Japanese string from the extracted JSON to a table, with statistics.

Command: cgls translation export
Columns: file, json path, command, textId, voiceId, text (newlines written as \\n).
"""
import collections
import json
import os
import re
from pathlib import Path
from typing import Any, cast

# (path, command, key, the object holding the text, text)
type Found = tuple[str, str, str, dict[str, Any], str]

JAPANESE = re.compile("[ぁ-ゖァ-ヺ一-龠]")
LATIN_WORD = re.compile(r"[A-Za-z]{3,}(?: [A-Za-z]{2,}){2,}")
RUBY = re.compile(r"\[[^\[\]:]+:[^\[\]:]+\]")
VARIANT = re.compile(r"%[^%]+%[^%]+%")
TAG = re.compile(r"<[^<>]+>")


def walk(
    node: Any, path: str, command: str, found: list[Found], english: list[tuple[str, str]]
) -> None:
    if isinstance(node, dict):
        obj = cast(dict[str, Any], node)
        for key, value in obj.items():
            if isinstance(value, str):
                if JAPANESE.search(value):
                    found.append((path + "/" + key, command, key, obj, value))
                elif LATIN_WORD.search(value) and "/" not in value:
                    english.append((key, value))
            else:
                walk(value, path + "/" + key, key if isinstance(value, dict) else command, found, english)
    elif isinstance(node, list):
        items = cast(list[Any], node)
        for index, value in enumerate(items):
            walk(value, f"{path}/{index}", command, found, english)


def main(root: Path, out_path: Path) -> None:
    files = bad = 0
    keys: collections.Counter[str] = collections.Counter()
    commands: collections.Counter[str] = collections.Counter()
    types: collections.Counter[str] = collections.Counter()
    type_chars: collections.Counter[str] = collections.Counter()
    unique: dict[str, int] = {}
    total_chars = 0
    features: collections.Counter[str] = collections.Counter()
    english: collections.Counter[tuple[str, str]] = collections.Counter()
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        out.write("file\tpath\tcommand\ttextId\tvoiceId\ttext\n")
        for folder, _, names in os.walk(root):
            for name in names:
                full = os.path.join(folder, name)
                rel = os.path.relpath(full, root)
                parts = rel.split(os.sep)
                kind = "/".join(parts[1:3]) if parts[0] == "json_assets_json" and parts[1] == "adv" else parts[1] if len(parts) > 1 else parts[0]
                files += 1
                try:
                    with open(full, encoding="utf-8-sig") as file:
                        data: Any = json.load(file)
                except Exception:
                    bad += 1
                    continue
                found: list[Found] = []
                latin: list[tuple[str, str]] = []
                walk(data, "", "", found, latin)
                for key, value in latin:
                    english[(key, value[:70])] += 1
                for path, command, key, node, value in found:
                    keys[key] += 1
                    commands[command] += 1
                    types[kind] += 1
                    type_chars[kind] += len(value)
                    total_chars += len(value)
                    unique[value] = 1
                    if RUBY.search(value):
                        features["ruby [base:reading]"] += 1
                    if VARIANT.search(value):
                        features["hero variant %m%f%"] += 1
                    if "[HERO_NAME]" in value:
                        features["[HERO_NAME]"] += 1
                    if TAG.search(value):
                        features["rich text tag"] += 1
                    flat = value.replace("\t", " ").replace("\r", "").replace("\n", "\\n")
                    out.write(f"{rel}\t{path}\t{command}\t{node.get('textId', '')}\t{node.get('voiceId', '')}\t{flat}\n")
    print("files", files, "unparsed", bad)
    print("strings", sum(keys.values()), "unique", len(unique), "chars", total_chars, "unique chars", sum(map(len, unique)))
    print("keys", keys.most_common(20))
    print("commands", commands.most_common(20))
    print("features", dict(features))
    print("types", [(k, v, type_chars[k]) for k, v in types.most_common(25)])
    print("english-looking strings", sum(english.values()), english.most_common(20))
