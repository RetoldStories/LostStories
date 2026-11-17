"""Extract the web app and game data lists from the Chromium blockfile cache.

Command: cgls web extract <work dir>
Writes <work dir>/app/<path> for /web/ files and <work dir>/master/<list>.json for
game data lists from /api/page/. Lists holding account data are dropped before
anything is written. Query strings are never written or printed. Only the Cache
folder is copied, to a temporary folder that is removed afterwards. Cookies and
storage folders are never touched.
"""
import collections
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

# The cache reader and the account-data rules live in the contributor script, so both sides
# use the same ones.
from cgls.contrib.collect_game_data import ACCOUNT_DATA, ACCOUNT_FIELD, HOST, Cache, Entry, decode
from cgls.paths import WEBVIEW_CACHE as SOURCE

__all__ = ["ACCOUNT_DATA", "ACCOUNT_FIELD", "HOST", "Cache", "Entry", "decode", "main"]


def main(work: Path) -> None:
    temp = tempfile.mkdtemp()
    copy = os.path.join(temp, "Cache")
    shutil.copytree(SOURCE, copy)
    newest_list: dict[str, tuple[int, list[Any]]] = {}
    list_pages: collections.defaultdict[str, set[str]] = collections.defaultdict(set)
    pages: collections.Counter[str] = collections.Counter()
    app_files = dropped = 0
    try:
        cache = Cache(copy)
        for url, created, sizes, addrs in cache.entries():
            clean = url.split("?")[0]
            if HOST not in clean:
                continue
            path = clean.split(HOST + "/", 1)[1]
            if not (0 < sizes[1] < 64 * 1024 * 1024):
                continue
            try:
                body = decode(cache.read(addrs[1], sizes[1]))
            except OSError:
                continue
            if path.startswith("web/") and path.endswith((".js", ".html", ".json", ".css")):
                target = os.path.join(work, "app", *path.split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as out:
                    out.write(body)
                app_files += 1
            elif path.startswith("api/page/"):
                page = path.split("/")[2]
                pages[page] += 1
                try:
                    data: dict[str, Any] = json.loads(body)
                except ValueError:
                    continue
                for key, value in data.items():
                    if ACCOUNT_DATA.match(key) or (isinstance(value, list) and ACCOUNT_FIELD.search(json.dumps(value))):
                        dropped += 1
                    elif isinstance(value, list) and value:
                        list_pages[key].add(page)
                        if key not in newest_list or created > newest_list[key][0]:
                            newest_list[key] = (created, value)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    master = os.path.join(work, "master")
    os.makedirs(master, exist_ok=True)
    for key, (_, value) in newest_list.items():
        with open(os.path.join(master, key + ".json"), "w", encoding="utf-8") as out:
            json.dump(value, out, ensure_ascii=False)
    with open(os.path.join(master, "_pages.json"), "w", encoding="utf-8") as out:
        json.dump({key: sorted(value) for key, value in list_pages.items()}, out, ensure_ascii=False, indent=0)
    print("app files", app_files, "master lists", len(newest_list), "account fields dropped", dropped)
    print("api responses per page", pages.most_common())
    print("temp copy removed", not os.path.exists(temp))
