"""Map Addressables bundles to Unity cache files (read-only on the game data).

Command: cgls game catalog-index
Output columns: catalog, bundle id, bundle name, hash, cache file name, cache file exists
"""
import base64
import json
import os
import re
import struct
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from cgls.paths import BUNDLE_CACHE as CACHE_DIR, CATALOG_DIR
CATALOGS = ("catalog.json", "Json_catalog.json", "Binary_catalog.json")
JSON_OBJECT = re.compile(r'\{.*\}', re.S)


def read_options(extra: bytes, offset: int) -> dict[str, Any] | None:
    """Read one JsonObject entry of m_ExtraDataString and return its JSON dict."""
    kind = extra[offset]
    if kind != 7:
        return None
    pos = offset + 1
    for _ in range(2):  # assembly name, class name
        pos += 1 + extra[pos]
    size = struct.unpack_from("<i", extra, pos)[0]
    pos += 4
    return json.loads(extra[pos:pos + size].decode("utf-16-le"))


def bundles(path: str) -> Iterator[tuple[str, str, str]]:
    with open(path, encoding="utf-8") as file:
        catalog: dict[str, Any] = json.load(file)
    ids: list[str] = catalog["m_InternalIds"]
    extra = base64.b64decode(catalog["m_ExtraDataString"])
    data = base64.b64decode(catalog["m_EntryDataString"])
    count = struct.unpack_from("<i", data, 0)[0]
    seen: set[str] = set()
    for i in range(count):
        internal, _, _, _, data_index, _, _ = struct.unpack_from("<7i", data, 4 + 28 * i)
        bundle_id = ids[internal]
        if not bundle_id.endswith(".bundle") or data_index < 0 or bundle_id in seen:
            continue
        seen.add(bundle_id)
        options = read_options(extra, data_index)
        if options:
            yield bundle_id, options.get("m_BundleName", ""), options.get("m_Hash", "")


def main(out_path: Path) -> None:
    cached = set(os.listdir(CACHE_DIR))
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        out.write("catalog\tbundle_id\tbundle_name\thash\tcache_file\texists\n")
        for name in CATALOGS:
            total = found = 0
            for bundle_id, bundle_name, hash_ in bundles(os.path.join(CATALOG_DIR, name)):
                cache_file = f"{bundle_name}_{hash_}"
                exists = cache_file in cached
                total += 1
                found += exists
                out.write(f"{name}\t{bundle_id}\t{bundle_name}\t{hash_}\t{cache_file}\t{int(exists)}\n")
            print(f"{name}: {total} bundles, {found} found in cache")
