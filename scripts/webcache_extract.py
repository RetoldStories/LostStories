"""Extract the web app and game data lists from the Chromium blockfile cache.

Usage: python -I webcache_extract.py <work dir>   (brotli comes with the UnityPy venv)
Writes <work dir>/app/<path> for /web/ files and <work dir>/master/<list>.json for
game data lists from /api/page/. Lists holding account data are dropped before
anything is written. Query strings are never written or printed. Only the Cache
folder is copied, to a temporary folder that is removed afterwards. Cookies and
storage folders are never touched.
"""
import collections
import gzip
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import zlib

import brotli

SOURCE = os.path.join(os.path.expanduser("~"), r"AppData\LocalLow\dmm\ロススト\Vuplex.WebView\chromium-cache\Cache")
HOST = "app.lost-stories.net"
BLOCK_SIZES = {2: 256, 3: 1024, 4: 4096}
HEADER_SIZE = 8192
ACCOUNT_DATA = re.compile(r"^(user|closedUser|gameUser|guild|unapproved|deleted|floating|present|room|itemRequest)", re.I)
ACCOUNT_FIELD = re.compile(r'"(guildMemberId|memberId|userId|gameUserId|viewerId|friendId|playerName|myPageCard|ownFlag)"')


class Cache:
    def __init__(self, folder):
        self.folder = folder
        self.blocks = {}

    def read(self, addr, size):
        if not addr & 0x80000000:
            return b""
        kind = (addr >> 28) & 7
        if kind == 0:
            with open(os.path.join(self.folder, f"f_{addr & 0x0FFFFFFF:06x}"), "rb") as file:
                return file.read(size)
        name = f"data_{(addr >> 16) & 0xFF}"
        if name not in self.blocks:
            with open(os.path.join(self.folder, name), "rb") as file:
                self.blocks[name] = file.read()
        start = HEADER_SIZE + (addr & 0xFFFF) * BLOCK_SIZES[kind]
        return self.blocks[name][start:start + size]

    def entries(self):
        with open(os.path.join(self.folder, "data_1"), "rb") as file:
            data = file.read()
        for start in range(HEADER_SIZE, len(data) - 255, 256):
            entry = data[start:start + 256]
            created = struct.unpack_from("<Q", entry, 24)[0]
            key_len, long_key = struct.unpack_from("<iI", entry, 32)
            sizes = struct.unpack_from("<4i", entry, 40)
            addrs = struct.unpack_from("<4I", entry, 56)
            if not created or not 0 < key_len < 8192:
                continue
            key = self.read(long_key, key_len) if long_key else entry[96:96 + key_len]
            match = re.search(rb"https?://[^\s\x00]+", key)
            if match:
                yield match.group().decode("ascii", "ignore"), created, sizes, addrs


def decode(body):
    for function in (brotli.decompress, gzip.decompress, zlib.decompress):
        try:
            return function(body)
        except Exception:
            pass
    return body


def main(work):
    temp = tempfile.mkdtemp()
    copy = os.path.join(temp, "Cache")
    shutil.copytree(SOURCE, copy)
    newest_list = {}
    list_pages = collections.defaultdict(set)
    pages = collections.Counter()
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
                    data = json.loads(body)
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
