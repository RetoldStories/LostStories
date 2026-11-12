"""Pack the added and changed game files from a compare_backup.py list into a supplement archive.

Usage: python -I -X utf8 backup_supplement.py <diff.tsv> <out.7z>
Read-only on the game data. Paths keep the full backup's layout (codegeass, ロススト, dmm_ロススト),
so the supplement unpacks over the full backup. The diff list is packed alongside. Needs 7z on
PATH. Run it with the game closed: "unreadable" rows (locked files) make it stop.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

PARENTS = {
    "codegeass": Path(r"D:\Games"),
    "ロススト": Path(r"C:\Users\<user>\AppData\LocalLow\dmm"),
    "dmm_ロススト": Path(r"C:\Users\<user>\AppData\LocalLow\Unity"),
}


def main(diff, out):
    diff, out = Path(diff).resolve(), Path(out).resolve()
    with open(diff, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if locked := [r["path"] for r in rows if r["status"] == "unreadable"]:
        sys.exit(f"{len(locked)} files were locked when the list was made, close the game and rerun compare_backup.py")
    if out.exists():
        sys.exit(f"{out} exists, refusing to add to it")
    by_root = {}
    for r in rows:
        if r["status"] in ("added", "changed"):
            by_root.setdefault(r["path"].split("\\")[0], []).append(r["path"])
    with tempfile.TemporaryDirectory() as tmp:
        for root, paths in by_root.items():
            lst = Path(tmp) / "list.txt"
            lst.write_text("\n".join(paths) + "\n", encoding="utf-8")
            subprocess.run(["7z", "a", "-sccUTF-8", "-scsUTF-8", "-mx=9", str(out), f"@{lst}"],
                           cwd=PARENTS[root], check=True, stdout=subprocess.DEVNULL)
            print(f"{root}: {len(paths)} files")
    subprocess.run(["7z", "a", "-sccUTF-8", "-mx=9", str(out), diff.name], cwd=diff.parent, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["7z", "t", "-sccUTF-8", str(out)], check=True, stdout=subprocess.DEVNULL)
    print(f"ok: {out} ({out.stat().st_size:,} bytes), tested")


if __name__ == "__main__":
    main(*sys.argv[1:])
