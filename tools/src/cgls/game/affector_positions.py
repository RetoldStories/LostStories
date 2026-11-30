"""Find the parameter positions of every affector class (static, regex based).

Reads local/work/game/src/Zero.Battle.Affector and the creator/behaviour classes named in
local/work/server/offline/affector_codes.tsv. For each class it walks the base chain and collects
  - the members of every `enum Parameter` (position names, in order, base first),
  - every `parameters[N]` / `Parameters[N]` read with the field it is stored in,
  - the Parse helpers used (int.TryParse, float.TryParse, bool, enum).
Writes local/work/server/offline/affector_positions.tsv (class, chain, enum_names, reads).
Nothing is executed. Heuristic: a class with neither enum nor reads is listed as 'none found'.
"""
import csv
import re
from pathlib import Path

files: dict[str, Path] = {}


def index_sources(src: Path) -> None:
    for p in Path(src).rglob('*.cs'):
        files.setdefault(p.stem, p)


def text(cls: str) -> str:
    p = files.get(cls)
    return p.read_text(encoding='utf-8', errors='replace') if p else ''


BASE_RX = re.compile(r'\bclass\s+(\w+)(?:<[^>]*>)?\s*(?:\([^)]*\))?\s*:\s*([\w.<>, ]+?)\s*(?:\(|where|\{|\r?\n)')
ENUM_RX = re.compile(r'enum\s+Parameter\w*\s*(?::\s*\w+)?\s*\{([^}]*)\}', re.S)
READ_RX = re.compile(r'(?:(\w+)\s*=\s*[^;\n]*?)?[Pp]arameters\[(\d+|\(int\)\s*Parameter\.\w+|Parameter\.\w+)\]')
PARSE_RX = re.compile(r'(int|float|bool|double|long)\.TryParse\([\w.]*[Pp]arameters\[([^\]]+)\],\s*out\s+(?:var|\w+)\s+(\w+)\)')


def base_of(src: str, cls: str) -> str:
    for m in BASE_RX.finditer(src):
        if m.group(1) == cls:
            first = m.group(2).split(',')[0].strip()
            first = re.sub(r'<.*', '', first).split('.')[-1]
            return first
    return ''


def chain(cls: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    while cls and cls not in seen and cls in files:
        seen.add(cls)
        out.append(cls)
        cls = base_of(text(cls), cls)
    return out


def enum_names(src: str) -> list[str]:
    m = ENUM_RX.search(src)
    if not m:
        return []
    return [re.sub(r'\s*=.*', '', x).strip() for x in m.group(1).split(',') if x.strip()]


def reads(src: str) -> list[str]:
    found: list[str] = []
    for m in PARSE_RX.finditer(src):
        found.append('%s[%s]->%s' % (m.group(1), m.group(2).strip(), m.group(3)))
    for m in re.finditer(r'\w+\s*=\s*[^;\n]*[Pp]arameters\[([^\]]+)\][^;\n]*;', src):
        line = m.group(0).strip()
        lhs = line.split('=')[0].strip()
        found.append('%s<-[%s]' % (lhs, m.group(1)))
    return list(dict.fromkeys(found))


KEY_RX = re.compile(r'(?:TryGet\w*Param\(parameters,|parameters\.TryGetValue\()\s*"(\w+)"')
NUM_RX = re.compile(r'parameterNum\s*=\s*(\d+)')
VALID_RX = re.compile(r'IsValidParameterNum\((\d+)\)')


def keys(src: str) -> list[str]:
    found: list[str] = KEY_RX.findall(src)
    return list(dict.fromkeys(found))


def describe(cls: str) -> tuple[list[str], list[str], list[str]]:
    ch = chain(cls)
    names: list[str] = []
    rd: list[str] = []
    for c in reversed(ch):  # base first
        s = text(c)
        n = enum_names(s)
        if n:
            names.append('%s:%s' % (c, '/'.join(n)))
        rd.extend('%s: %s' % (c, r) for r in reads(s))
        k = keys(s)
        if k:
            rd.append('%s: keys %s' % (c, '/'.join(k)))
        for m in NUM_RX.findall(s):
            rd.append('%s: parameterNum %s' % (c, m))
        for m in VALID_RX.findall(s):
            rd.append('%s: IsValidParameterNum %s' % (c, m))
    return ch, names, rd


def summary(row: dict[str, str]) -> tuple[str, str]:
    """Best parameter list for one row of affector_codes.tsv: (text, how)."""
    if row['parameters']:
        return row['parameters'], 'preset'
    best = ''
    for k in ('behaviour', 'creator'):
        c = row[k]
        if not c:
            continue
        _, names, rd = describe(c)
        enums = [n.split(':', 1)[1] for n in names]
        if enums:
            best = max(enums, key=lambda e: e.count('/'))
            return best.replace('PARAMETER_', ''), 'enum'
        ks = [r.split('keys ', 1)[1] for r in rd if 'keys ' in r]
        if ks:
            return ks[-1].replace('/', ','), 'keys'
        nums = [r.rsplit(' ', 1)[1] for r in rd if 'parameterNum' in r]
        if nums and nums[-1] != '0':
            return '%s parameter(s), fixed by the class' % nums[-1], 'parameterNum'
        if any('IsValidParameterNum' in r for r in rd):
            return 'count checked, no names', 'count'
    return '', 'none'


def main(src: Path, offline: Path) -> None:
    """Read <offline>/affector_codes.tsv and the sources in <src>; write two tables to <offline>."""
    index_sources(src)
    OUT = Path(offline) / 'affector_positions.tsv'
    with open(Path(offline) / 'affector_codes.tsv', encoding='utf-8') as codes:
        rows = list(csv.DictReader(codes, delimiter='\t'))
    classes: list[str] = []
    for r in rows:
        for k in ('creator', 'behaviour'):
            c = r[k]
            if c and c not in classes:
                classes.append(c)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['class', 'chain', 'enum_names', 'reads'])
        none = 0
        for c in classes:
            ch, names, rd = describe(c)
            if not names and not rd:
                none += 1
            w.writerow([c, '>'.join(ch), ' | '.join(names), ' ; '.join(rd)])
    print('classes', len(classes), 'with nothing found', none, '->', OUT)
    OUT2 = Path(offline) / 'affector_codes_positions.tsv'
    with open(OUT2, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['code', 'creator', 'behaviour', 'positions', 'how'])
        tally: dict[str, int] = {}
        for r in rows:
            s, how = summary(r)
            tally[how] = tally.get(how, 0) + 1
            w.writerow([r['code'], r['creator'], r['behaviour'], s, how])
    print('rows', len(rows), tally, '->', OUT2)
