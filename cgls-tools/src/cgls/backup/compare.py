"""Compare the live game folders against the backup archive (read-only on the game data).

Input: a `7z l -slt -sccUTF-8 <backup.7z>` listing. Same size: compares CRC32 with the archive's
CRC. Output columns: status (added, removed, changed, unreadable = locked by the running game),
path, sizes and modification times.
"""
import collections
import datetime
import os
import zlib
from pathlib import Path

from cgls.paths import GAME_ROOTS


def read_listing(listing: Path) -> dict[str, tuple[int, str, str]]:
    backup: dict[str, tuple[int, str, str]] = {}
    cur: dict[str, str] = {}
    for line in Path(listing).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("Path = "):
            cur = {"path": line[7:]}
        elif " = " in line and cur:
            key, value = line.split(" = ", 1)
            cur[key] = value
            if key == "Block":
                if "D" not in cur.get("Attributes", "") and cur["path"].split("\\")[0] in GAME_ROOTS:
                    backup[cur["path"]] = (int(cur["Size"] or 0), cur["CRC"], cur["Modified"][:19])
                cur = {}
    return backup


def live_files() -> dict[str, Path]:
    live: dict[str, Path] = {}
    for top, root in GAME_ROOTS.items():
        for folder, _, names in os.walk(root):
            for name in names:
                path = Path(folder) / name
                live[top + "\\" + str(path.relative_to(root))] = path
    return live


def crc(path: Path) -> str | None:
    value = 0
    try:
        with open(path, "rb") as file:
            while block := file.read(1 << 22):
                value = zlib.crc32(block, value)
    except OSError:
        return None
    return f"{value:08X}"


def main(listing: Path, out: Path) -> None:
    backup, live = read_listing(listing), live_files()
    rows: list[tuple[str, str, int | str, int | str, str, str]] = []
    for rel in sorted(set(backup) | set(live)):
        if rel not in live:
            size, _, mtime = backup[rel]
            rows.append(("removed", rel, size, "", mtime, ""))
            continue
        stat = live[rel].stat()
        mtime = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        if rel not in backup:
            rows.append(("added", rel, "", stat.st_size, "", mtime))
            continue
        size, checksum, old_mtime = backup[rel]
        if size != stat.st_size:
            rows.append(("changed", rel, size, stat.st_size, old_mtime, mtime))
        elif size and (value := crc(live[rel])) != checksum:
            rows.append(("unreadable" if value is None else "changed", rel, size, stat.st_size, old_mtime, mtime))
    with open(out, "w", encoding="utf-8", newline="") as file:
        file.write("status\tpath\tbackup_size\tlive_size\tbackup_mtime\tlive_mtime\n")
        for row in rows:
            file.write("\t".join(map(str, row)) + "\n")
    print(f"backup files {len(backup)}, live files {len(live)}")
    print(collections.Counter((row[0], row[1].split("\\")[0]) for row in rows))
