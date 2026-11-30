"""Write the manifest of the live game folders for contributors (read-only on the game data).

Output: a gzipped TSV (area, path, size, SHA-256) of every game content file, for the
contributor script cgls/contrib/collect_game_data.py, which finds the files a contributor has
and we lack. The personal folders are left out by the same rule the contributor script uses,
so the manifest holds no account data.
"""
import datetime
import gzip
from pathlib import Path

from cgls.contrib.collect_game_data import INSTALL, MANIFEST_HEADER, default_roots, game_files, sha256
from cgls.paths import GAME_ROOTS


def main(out: Path, game: Path | None = None) -> None:
    """`game` is the install folder (holding ロススト.exe); default: CGLS_GAME or the DMM Game Player's."""
    roots = default_roots(game) if game else GAME_ROOTS
    if not (roots[INSTALL] / "ロススト.exe").is_file():
        raise SystemExit(f"not the game's install folder (no ロススト.exe): {roots[INSTALL]}; pass it with --game")
    lines: list[str] = []
    total = 0
    for count, (area, rel, full) in enumerate(game_files(roots), 1):
        size = full.stat().st_size
        total += size
        lines.append(f"{area}\t{rel}\t{size}\t{sha256(full)}")
        if count % 5000 == 0:
            print(f"  {count} files hashed")
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8", newline="\n") as file:
        file.write(f"{MANIFEST_HEADER}\n# created {datetime.date.today().isoformat()}\n")
        file.write("area\tpath\tsize\tsha256\n")
        file.write("\n".join(sorted(lines)) + "\n")
    print(f"{len(lines)} files, {total:,} bytes -> {out}")
