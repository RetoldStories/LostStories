"""Write every TextAsset of the given bundles to a folder (read-only on the game data).

Command: cgls game textassets <out dir> <bundle file> [...]
Example: the prologue battle start files (Data/BattleStartData/Prologue/prologue_01 and _02),
whose cache file names are in data/research/game/index/bundles.tsv. Writes <out dir>/<asset name>.json.
"""
import os
from pathlib import Path
from typing import Any

import UnityPy


def main(out: Path, *bundles: Path) -> None:
    os.makedirs(out, exist_ok=True)
    for path in bundles:
        with open(path, "rb") as file:
            # UnityPy has no type information: its objects are Any.
            env: Any = UnityPy.load(file.read())
        for obj in env.objects:
            if obj.type.name != "TextAsset":
                continue
            asset = obj.read()
            script = asset.m_Script
            data = script.encode("utf-8", "surrogateescape") if isinstance(script, str) else bytes(script)
            with open(os.path.join(out, asset.m_Name + ".json"), "wb") as target:
                target.write(data)
            print(asset.m_Name, len(data))
