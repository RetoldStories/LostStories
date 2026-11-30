"""Copy JSON bundles from the Unity cache to local/work/ and extract their TextAssets.

Needs UnityPy. Run with tools\\unitypy\\.venv\\Scripts\\python.exe -I.
Command: cgls translation story-json [--filter text]
The game cache is only read. Bundles are copied to <work dir>/bundles and text
goes to <work dir>/json, in the folder layout of the bundle id.
"""
import os
import shutil
from pathlib import Path
from typing import Any

import UnityPy

from cgls.paths import BUNDLE_CACHE as CACHE_DIR
PREFIX = "{Zero.Config.Environment.URL}/"


def main(tsv: Path, work: Path, needle: str = "") -> None:
    bundle_dir = os.path.join(work, "bundles")
    json_dir = os.path.join(work, "json")
    os.makedirs(bundle_dir, exist_ok=True)
    done = errors = assets = 0
    other_types: dict[str, int] = {}
    with open(tsv, encoding="utf-8") as rows:
        next(rows)
        for row in rows:
            catalog, bundle_id, _, _, cache_file, exists = row.rstrip("\n").split("\t")
            if catalog != "Json_catalog.json" or exists != "1" or needle not in bundle_id:
                continue
            copy = os.path.join(bundle_dir, cache_file)
            if not os.path.exists(copy):
                shutil.copy2(os.path.join(CACHE_DIR, cache_file), copy)
            rel = os.path.splitext(bundle_id[len(PREFIX):])[0]
            target = os.path.join(json_dir, *rel.split("/"))
            try:
                # UnityPy has no type information: its objects are Any.
                env: Any = UnityPy.load(copy)
                for obj in env.objects:
                    kind = obj.type.name
                    if kind == "TextAsset":
                        data = obj.read()
                        os.makedirs(target, exist_ok=True)
                        with open(os.path.join(target, data.m_Name + ".json"), "wb") as out:
                            out.write(data.m_Script.encode("utf-8", "surrogateescape"))
                        assets += 1
                    elif kind != "AssetBundle":
                        other_types[kind] = other_types.get(kind, 0) + 1
                done += 1
            except Exception as error:
                errors += 1
                print("ERROR", bundle_id, repr(error)[:200])
    print(f"bundles ok {done}, errors {errors}, text assets {assets}, other objects {other_types}")
