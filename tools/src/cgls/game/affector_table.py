"""Build a table of the battle affector codes from the decompiled factories.

Command: cgls game affectors
Reads Zero.Battle.Affector/Battle{Passive,Active}AffectorFactory.cs, ArenaBattleActiveAffectorFactory.cs,
the Instant*AffectorData classes in Zero.Battle, ParameterMappingKeyNamePresets.cs and
Zero.Unit.Skill/AffectorCode.cs. For every affector code it records the factory, the target
condition preset, the creator class, the behaviour class (for the generic NewBattleAffector),
the named parameter list (a ParameterMappingKeyNamePresets entry, or the names the creator class
itself mentions) and where the information came from. Static analysis of decompiled C#, so it is
a heuristic: the creator expressions are matched with regular expressions, not parsed. A code can
have several rows (the arena factory overrides some codes of the normal active factory).
Output columns: code, factory, target_condition, creator, behaviour, parameters, source.
"""
import csv
import re
from pathlib import Path

FACTORIES = [
    ("passive", "Zero.Battle.Affector/BattlePassiveAffectorFactory.cs"),
    ("active", "Zero.Battle.Affector/BattleActiveAffectorFactory.cs"),
    ("arena_active", "Zero.Battle.Affector/ArenaBattleActiveAffectorFactory.cs"),
]


def preset_keys(source: str) -> dict[str, list[str]]:
    """Map preset name to its list of key names in ParameterMappingKeyNamePresets."""
    keys: dict[str, list[str]] = {}
    constants = dict(re.findall(r'public const string (\w+) = "(\w+)"', source))
    for name, body in re.findall(r"public static readonly string\[\] (\w+) = new string\[\d+\] \{(.*?)\};", source, re.S):
        keys[name] = [constants.get(part.strip().split(".")[-1], part.strip().strip('"')) for part in body.split(",") if part.strip()]
    return keys


def class_keys(root: Path, name: str, cache: dict[str, list[str]]) -> list[str]:
    """Parameter names a class mentions in its own source: preset keys and string array literals."""
    if name in cache:
        return cache[name]
    found: list[str] = []
    for path in root.glob("Zero.Battle.Affector*/%s.cs" % name):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        found += re.findall(r"ParameterMappingKeyNamePresets\.(\w+)", text)
        for literal in re.findall(r"new string\[\d*\]\s*\{([^}]*)\}", text):
            found.append(literal.replace('"', "").replace(" ", ""))
    cache[name] = list(dict.fromkeys(found))
    return cache[name]


def chunks_of(factory: str, text: str) -> list[tuple[str, str]]:
    """Yield (code, text of its creator expression) for one factory file."""
    if factory == "arena_active":
        # the arena variant adds creators one line at a time: Creators.Add(AffectorCode.X, ...)
        found: list[tuple[str, str]] = re.findall(r"Creators\.Add\(AffectorCode\.(\w+),(.*)", text)
        return found
    parts = re.split(r"\{\s*\n\s*AffectorCode\.(\w+),", text)
    return [(parts[i], parts[i + 1].split("\n\t\t\t},")[0]) for i in range(1, len(parts), 2)]


def main(root: Path, out: Path) -> None:
    all_codes: list[str] = re.findall(r"^\t(\w+)[,\s]*$", (root / "Zero.Unit.Skill/AffectorCode.cs").read_text(encoding="utf-8-sig"), re.M)
    presets = preset_keys((root / "Zero.Battle.Affector/ParameterMappingKeyNamePresets.cs").read_text(encoding="utf-8-sig"))
    rows: dict[str, list[list[str]]] = {}
    cache: dict[str, list[str]] = {}
    for factory, rel in FACTORIES:
        path = root / rel
        if not path.exists():
            continue
        for code, block in chunks_of(factory, path.read_text(encoding="utf-8-sig")):
            target = re.search(r"BattleAffectorTargetConditionPresets\.(\w+)", block)
            creator = re.search(r"=> new (\w+)\(", block)
            behaviour = re.search(r"new (\w+Behaviour)\(", block)
            preset = re.search(r"ParameterMappingKeyNamePresets\.(\w+)", block)
            creator_name = creator.group(1) if creator else ""
            if preset and preset.group(1) in presets:
                params, source = ",".join(presets[preset.group(1)]), "preset " + preset.group(1)
            else:
                params, source = ",".join(class_keys(root, behaviour.group(1) if behaviour else creator_name, cache)), "class source"
            rows.setdefault(code, []).append([code, factory, target.group(1) if target else "", creator_name, behaviour.group(1) if behaviour else "", params, source])
    # instant affectors are built in code from Instant*AffectorData classes, not by a factory
    for path in sorted((root / "Zero.Battle").glob("Instant*AffectorData.cs")):
        for code in re.findall(r"affectorCode = AffectorCode\.(\w+)\.ToString\(\)", path.read_text(encoding="utf-8-sig")):
            rows.setdefault(code, []).append([code, "instant", "", path.stem, "", "", "instant affector data class"])
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["code", "factory", "target_condition", "creator", "behaviour", "parameters", "source"])
        for code in all_codes:
            for row in rows.get(code, [[code, "", "", "", "", "", "no creator found"]]):
                writer.writerow(row)
    print("codes in enum", len(all_codes), "with a creator", sum(1 for c in all_codes if c in rows), "rows", sum(len(v) for v in rows.values()))
