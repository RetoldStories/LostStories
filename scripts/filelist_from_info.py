"""Rebuild the game's on-demand file list (filelist.json) from the local .info files.

Usage: python -I filelist_from_info.py <raw_data dir> <out file>
Reads every <path>.info under the raw_data folder (read-only). Each holds
"type;hash;size;labels" (see Zero.Common.ResourceManagement.FileDataRecord) and
becomes one record of {"Records":[{"Type","Path","Hash","Size","Labels"}]}, the shape
Unity's JsonUtility reads in FileDataList. Paths use "/" and have no ".info" suffix.
The result only lists files that exist on this PC.
"""
import json
import sys
from pathlib import Path


def parse(text):
    parts = text.strip().split(";")
    kind = int(parts[0]) if parts and parts[0].lstrip("-").isdigit() else 0
    hash_ = parts[1] if len(parts) > 1 else ""
    size = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    labels = parts[3].split(",") if len(parts) > 3 and parts[3] else []
    return kind, hash_, size, labels


def main():
    root = Path(sys.argv[1])
    out = Path(sys.argv[2])
    records, bad = [], []
    for info in sorted(root.rglob("*.info")):
        rel = info.relative_to(root).as_posix()[:-len(".info")]
        try:
            kind, hash_, size, labels = parse(info.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bad.append(rel)
            continue
        records.append({"Type": kind, "Path": rel, "Hash": hash_, "Size": size, "Labels": labels})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"Records": records}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    types = {}
    for r in records:
        types[r["Type"]] = types.get(r["Type"], 0) + 1
    labels = {}
    for r in records:
        for label in r["Labels"] or ["(none)"]:
            labels[label] = labels.get(label, 0) + 1
    print("records:", len(records), "unreadable:", len(bad), "types:", types, "labels:", labels,
          "total bytes:", sum(r["Size"] for r in records))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
