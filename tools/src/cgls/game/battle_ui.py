"""Inventory of the battle UI classes (Zero.Battle.UI*) and the Timeline classes (Zero.Timeline*, GameEngine.Timeline).

Static, regex based, nothing is run. For every .cs file it records the namespace folder, class name,
base class, line count and whether the file holds a Japanese string literal. Classes are grouped
by a name suffix or keyword. Writes local/work/server/offline/battle_ui_classes.tsv and prints the group table.
"""
import collections
import csv
import re
from pathlib import Path


CLASS_RX = re.compile(r'\b(?:class|struct|interface|enum)\s+(\w+)(?:<[^>]*>)?\s*(?:\([^)]*\))?\s*(?::\s*([\w.<>, ]+?))?\s*(?:\(|where|\{|\r?\n)')
JP_RX = re.compile(r'"[^"\n]*[぀-ヿ一-鿿][^"\n]*"')

GROUPS = [
    ('Navigation (tutorial hints)', r'Navigation'),
    ('Arena', r'Arena'),
    ('Guild raid', r'Raid|Guild'),
    ('Unit panels and icons', r'Unit|Chara|Character|Pilot|Icon|Status|Portrait'),
    ('Skill and KMF', r'Skill|Kmf|Knightmare|Cutin|CutIn'),
    ('Gauges, numbers and text', r'Gauge|Bar\b|Number|Count|Text|Label|Damage|Hp|Cost|Timer|Time'),
    ('Placement, map and panels', r'Place|Deploy|Map|Panel|Field|Grid|Cursor|Select|Range|Gimmick|Trap|Tower'),
    ('Buttons, menus, popups and results', r'Button|Menu|Popup|Dialog|Result|Reward|Pause|Retire|Setting|Window|Tab|List|Item'),
    ('Effects and animation', r'Effect|Anim|Fade|Flash|Shake|Tween|Motion'),
]


def group(name: str) -> str:
    for g, rx in GROUPS:
        if re.search(rx, name):
            return g
    return 'Other'


def main(src: Path, out: Path) -> None:
    """Scan the battle UI and Timeline folders of <src> and write the class table to <out>."""
    SRC, OUT = Path(src), Path(out)
    rows: list[tuple[str, str, str, int, bool, str]] = []
    for d in sorted(SRC.iterdir()):
        if not d.is_dir():
            continue
        if not (d.name.startswith('Zero.Battle.UI') or d.name.startswith('Zero.Timeline') or d.name == 'GameEngine.Timeline'):
            continue
        for p in sorted(d.glob('*.cs')):
            s = p.read_text(encoding='utf-8', errors='replace')
            m = CLASS_RX.search(s)
            name = m.group(1) if m else p.stem
            base = (m.group(2) or '').split(',')[0].strip() if m else ''
            jp = bool(JP_RX.search(s))
            rows.append((d.name, name, base, s.count('\n') + 1, jp, group(name) if d.name.startswith('Zero.Battle.UI') else 'Timeline'))

    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['folder', 'class', 'base', 'lines', 'japanese_literal', 'group'])
        w.writerows(rows)

    ui = [r for r in rows if r[0].startswith('Zero.Battle.UI')]
    tl = [r for r in rows if not r[0].startswith('Zero.Battle.UI')]
    print('UI classes', len(ui), 'Timeline classes', len(tl))
    c = collections.Counter(r[5] for r in ui)
    for g, n in c.most_common():
        print('%4d  %s' % (n, g))
    print('UI bases:', collections.Counter(r[2] for r in ui).most_common(10))
    print('Files with Japanese literals:', [(r[0], r[1]) for r in rows if r[4]])
    print('Timeline bases:', collections.Counter(r[2] for r in tl).most_common(8))
