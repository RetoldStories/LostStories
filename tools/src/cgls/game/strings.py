"""List Japanese string literals in the decompiled game code that a player may see.

Scans local/work/game/src/**/*.cs, skips lines that are exception or log messages (throw, LogError, LogWarning,
Debug.Log, Log(...)) and comments. Writes local/work/server/offline/code_japanese_strings.tsv
(folder, class, line, literal, context). Static and regex based: a literal on a log line that is
shown to the player anyway would be missed, a literal in dead code would be listed.
"""
import collections
import csv
import re
from pathlib import Path


JP = re.compile(r'"[^"\n]*[぀-ヿ一-鿿][^"\n]*"')
SKIP = re.compile(r'throw |Log(?:Error|Warning|Info|Exception|Facade)|Debug\.Log|\bLog\(|Console\.Write|^\s*//')

def main(src: Path, out: Path) -> None:
    """Scan <src>/**/*.cs and write the literal table to <out>."""
    SRC, OUT = Path(src), Path(out)
    rows: list[tuple[str, str, int, str, str, str]] = []
    for p in SRC.rglob('*.cs'):
        folder = p.parent.name
        for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            if not JP.search(line):
                continue
            skipped = bool(SKIP.search(line))
            for m in JP.finditer(line):
                rows.append((folder, p.stem, i, m.group(0), 'log' if skipped else 'visible', line.strip()[:120]))

    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['folder', 'class', 'line', 'literal', 'kind', 'context'])
        w.writerows(rows)

    vis = [r for r in rows if r[4] == 'visible']
    print('literals', len(rows), 'visible candidates', len(vis), 'in', len({(r[0], r[1]) for r in vis}), 'classes')
    for k, n in collections.Counter(r[0] for r in vis).most_common(20):
        print('%4d  %s' % (n, k))
