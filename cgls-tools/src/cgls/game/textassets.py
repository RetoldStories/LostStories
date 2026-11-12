"""Write every TextAsset of the given bundles to a folder (read-only on the game data).

Command: cgls game textassets <out dir> <bundle file> [...]
Example: the prologue battle start files (Data/BattleStartData/Prologue/prologue_01 and _02),
whose cache file names are in work/index/bundles.tsv. Writes <out dir>/<asset name>.json.
"""
import os

import UnityPy


def main(out, *bundles):
    os.makedirs(out, exist_ok=True)
    for path in bundles:
        with open(path, "rb") as file:
            env = UnityPy.load(file.read())
        for obj in env.objects:
            if obj.type.name != "TextAsset":
                continue
            asset = obj.read()
            script = asset.m_Script
            data = script.encode("utf-8", "surrogateescape") if isinstance(script, str) else bytes(script)
            with open(os.path.join(out, asset.m_Name + ".json"), "wb") as target:
                target.write(data)
            print(asset.m_Name, len(data))
