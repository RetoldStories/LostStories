# /// script
# requires-python = "==3.12.*"
# dependencies = ["brotli==1.2.1"]
# ///
"""Collect the Lost Stories game data you have and the maintainer lacks, without personal data.

Run it with uv, which brings Python and the one package it needs (brotli):

  uv run collect_game_data.py

It finds the game folder through the DMM Game Player (or pass --game "D:\\Games\\codegeass"),
and the maintainer's lists next to this script (game-manifest-*.tsv.gz, known-web-data-*.json.gz).
It reads your game folders and changes nothing in them, and it sends nothing anywhere.

Two parts, each compared with the maintainer's list and skipped if that list is missing:

Game files (needs no package): every game content file in the install folder and the two cache
  folders under AppData\\LocalLow, by path, size and SHA-256. Left out, never read: the web view's
  browser profile, logs, crash reports and analytics.
Web cache (needs brotli): the copy of the server's answers the game's built-in browser keeps, in
  ...\\Vuplex.WebView\\chromium-cache\\Cache. Only this Cache folder is read, never the cookies,
  the login or the browser storage beside it, and from it only game data is kept:
    web app files (/web/...: code, layouts, images), the same for every player
    game lists in page answers (events, gacha, shop, ...): a list is left out when its name is
      one of your account's models or when it holds any account field (user ids, player names)
    quest and chapter objects, taken out of your quest rows without the rows' fields (your
      progress, dates)
  As a last check, every item that contains text of your own account (your player name, comment
  or ids, read from the same cache) is left out too.
Recordings (only with --captures FOLDER, needs brotli; how to record: README.txt):
  traffic recorded with mitmproxy (*.flows).
  Kept: the bodies of the game's API calls, never the headers (login id, tokens). Left out: chat,
  device reports, login and account changes, payments, SNS links. Every person is masked: ids
  wherever they appear, and names and comments of any object that has such an id (you, friends,
  guild members, rankings). The same last check as for the web cache.

Writes into --out (default: lost-stories-data in the current folder):
  report.txt  what was found, in plain words
  report.tsv  the game files: added (you have it, the maintainer not), changed, missing
  send-me.zip report.txt plus everything new or changed: upload this file to a file hoster and send the link to the maintainer
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path
from typing import Any, Callable, Iterator, cast

# The version of this script (SemVer). It goes into report.txt and send-me.zip (about.json), so the
# maintainer knows which rules made a package; raise it with every change handed out.
__version__ = "0.5.0"

brotli_decompress: Callable[[bytes], bytes] | None
try:
    import brotli  # pyright: ignore[reportMissingTypeStubs] (a C extension without types)

    brotli_decompress = cast(Callable[[bytes], bytes], brotli.decompress)  # pyright: ignore[reportUnknownMemberType]
except ImportError:
    brotli_decompress = None

# (status, area, path, size, sha256, full path or None)
Row = tuple[str, str, str, int, str, Path | None]
# (area, path): (size, sha256)
Manifest = dict[tuple[str, str], tuple[int, str]]
Json = dict[str, Any]
# (url, created, the four stream sizes, the four stream addresses)
Entry = tuple[str, int, tuple[int, int, int, int], tuple[int, int, int, int]]

MANIFEST_HEADER = "# lost-stories game manifest 1"
KNOWN_FORMAT = "lost-stories web data 1"
INSTALL, DOWNLOADS, BUNDLES = "codegeass", "ロススト", "dmm_ロススト"
# Download cache folders that hold game data; everything else there is personal or session data.
DOWNLOAD_DATA = ("raw_data/", "com.unity.addressables/", "asset-bundle/")
# The web view's HTTP cache, inside the downloads folder; its siblings (cookies, storage) are never read.
WEB_CACHE = ("Vuplex.WebView", "chromium-cache", "Cache")
DMM_PRODUCT = "codegeass"

# Server answers: the game's host, and what in them is account data (the offline server keeps a
# copy in offline_server/prepare/webcache.py, checked by its tests).
HOST = "app.lost-stories.net"
# ("received...": what the account has received, e.g. receivedLoginBonusTotalList.)
ACCOUNT_DATA = re.compile(r"^(user|closedUser|gameUser|guild|unapproved|deleted|floating|present|room|itemRequest|received)", re.I)
ACCOUNT_FIELD = re.compile(r'"(guildMemberId|memberId|userId|gameUserId|viewerId|friendId|playerName|myPageCard|ownFlag)"')
# Fields of the account's user and gameUser whose text is searched for in everything sent.
PRIVATE_FIELDS = ("id", "snsUserId", "userId", "playerId", "name", "comment", "guildId", "guildMemberId", "transferId")
QUEST_KEYS = ("questId", "questType")
# Quest fields that differ between snapshots of one account (verified 2026-11-17: 481 of 481
# differences between two of the maintainer's own copies), left out when quests are compared.
QUEST_DRIFT = ("questDropLotteryInfoList",)
CHAPTER_KEYS = ("chapterId", "chapterType", "chapterNo")

# Chromium's block-file cache (the web view's format).
BLOCK_SIZES = {2: 256, 3: 1024, 4: 4096}
HEADER_SIZE = 8192


# Game files ---------------------------------------------------------------------------------------


def included(area: str, path: str) -> bool:
    """True for game content. `path` is relative to the area, with forward slashes."""
    if area == INSTALL:
        return not path.lower().endswith(".log")
    if area == DOWNLOADS:
        return path.startswith(DOWNLOAD_DATA)
    if area == BUNDLES:
        return path != "__info"  # the cache's own bookkeeping (timestamps)
    return False


def locallow() -> Path:
    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "AppData" / "LocalLow"


def default_roots(game: Path) -> dict[str, Path]:
    return {INSTALL: Path(game), DOWNLOADS: locallow() / "dmm" / "ロススト", BUNDLES: locallow() / "Unity" / "dmm_ロススト"}


def find_game() -> Path | None:
    """The install folder the DMM Game Player has for the game (its dmmgame.cnf), or None."""
    config = Path(os.environ.get("APPDATA", "")) / "dmmgameplayer5" / "dmmgame.cnf"
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
        for content in data.get("contents", []):
            if content.get("productId") == DMM_PRODUCT:
                return Path(content["detail"]["path"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def game_files(roots: dict[str, Path]) -> Iterator[tuple[str, str, Path]]:
    """Yield (area, relative path, full path) for every included file."""
    for area, root in roots.items():
        for folder, _, names in os.walk(root):
            for name in names:
                full = Path(folder) / name
                rel = full.relative_to(root).as_posix()
                if included(area, rel):
                    yield area, rel, full


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


def read_manifest(path: Path) -> Manifest:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        lines = file.read().splitlines()
    if not lines or lines[0] != MANIFEST_HEADER:
        sys.exit(f"{path} is not a game manifest")
    manifest: Manifest = {}
    for line in lines[1:]:
        if line.startswith(("#", "area\t")):
            continue
        area, rel, size, digest = line.split("\t")
        manifest[(area, rel)] = (int(size), digest)
    return manifest


def compare(manifest: Manifest, roots: dict[str, Path], quick: bool) -> list[Row]:
    """Return report rows (status, area, path, size, sha256, full path or None)."""
    rows: list[Row] = []
    seen: set[tuple[str, str]] = set()
    count = 0
    for area, rel, full in game_files(roots):
        count += 1
        if count % 5000 == 0:
            print(f"  {count} files checked")
        seen.add((area, rel))
        size = full.stat().st_size
        known = manifest.get((area, rel))
        # Bundle names carry a hash, so in quick mode same name and size counts as the same file.
        if known and known[0] == size and quick and area == BUNDLES:
            continue
        digest = sha256(full)
        if known is None:
            rows.append(("added", area, rel, size, digest, full))
        elif known != (size, digest):
            rows.append(("changed", area, rel, size, digest, full))
    for (area, rel), (size, digest) in sorted(manifest.items()):
        if (area, rel) not in seen:
            rows.append(("missing", area, rel, size, digest, None))
    print(f"  {count} files checked")
    return rows


def write_report(rows: list[Row], path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write("status\tarea\tpath\tsize\tsha256\n")
        file.writelines(f"{status}\t{area}\t{rel}\t{size}\t{digest}\n" for status, area, rel, size, digest, _ in rows)


# The web cache ------------------------------------------------------------------------------------


class Cache:
    """Read-only access to a copy of Chromium's block-file cache."""

    def __init__(self, folder: str | Path) -> None:
        self.folder = folder
        self.blocks: dict[str, bytes] = {}

    def read(self, addr: int, size: int) -> bytes:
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

    def entries(self) -> Iterator[Entry]:
        with open(os.path.join(self.folder, "data_1"), "rb") as file:
            data = file.read()
        for start in range(HEADER_SIZE, len(data) - 255, 256):
            entry = data[start:start + 256]
            created: int = struct.unpack_from("<Q", entry, 24)[0]
            key_len: int
            long_key: int
            key_len, long_key = struct.unpack_from("<iI", entry, 32)
            sizes: tuple[int, int, int, int] = struct.unpack_from("<4i", entry, 40)
            addrs: tuple[int, int, int, int] = struct.unpack_from("<4I", entry, 56)
            if not created or not 0 < key_len < 8192:
                continue
            key = self.read(long_key, key_len) if long_key else entry[96:96 + key_len]
            match = re.search(rb"https?://[^\s\x00]+", key)
            if match:
                yield match.group().decode("ascii", "ignore"), created, sizes, addrs


def decode(body: bytes) -> bytes:
    """The body as the server meant it: brotli, gzip or deflate undone."""
    decoders: list[Callable[[bytes], bytes]] = [gzip.decompress, zlib.decompress]
    if brotli_decompress is not None:
        decoders.insert(0, brotli_decompress)
    for function in decoders:
        try:
            return function(body)
        except Exception:
            pass
    return body


def server_answers(cache: Cache) -> Iterator[tuple[str, int, bytes]]:
    """(path after the host, created, decoded body) of every answer from the game's server, oldest first."""
    found: list[tuple[int, str, Entry]] = []
    for entry in cache.entries():
        url, created, sizes, _ = entry
        clean = url.split("?")[0]
        if HOST + "/" in clean and 0 < sizes[1] < 64 * 1024 * 1024:
            found.append((created, clean.split(HOST + "/", 1)[1], entry))
    for created, path, (_, _, sizes, addrs) in sorted(found, key=lambda f: f[0]):
        try:
            yield path, created, decode(cache.read(addrs[1], sizes[1]))
        except OSError:
            continue


def keep_largest(found: dict[int, Json], key: int, obj: Json) -> None:
    """Of two objects with one id, the one with more fields wins, then the later one."""
    if len(obj) >= len(found.get(key, {})):
        found[key] = obj


def collect_objects(value: Any, quests: dict[int, Json], chapters: dict[int, Json]) -> None:
    """Quest and chapter objects anywhere in an answer (only the objects, never the rows around them)."""
    if isinstance(value, dict):
        obj = cast(Json, value)
        if all(key in obj for key in QUEST_KEYS):
            keep_largest(quests, obj["questId"], obj)
        if all(key in obj for key in CHAPTER_KEYS):
            keep_largest(chapters, obj["chapterId"], obj)
        for item in obj.values():
            collect_objects(item, quests, chapters)
    elif isinstance(value, list):
        for item in cast(list[Any], value):
            collect_objects(item, quests, chapters)


def game_lists(answer: Json) -> Iterator[tuple[str, list[Any]]]:
    """(name, entries) of the lists in a page answer that are game data, not account data."""
    for key, value in answer.items():
        if not isinstance(value, list) or not value or ACCOUNT_DATA.match(key):
            continue
        if ACCOUNT_FIELD.search(json.dumps(value)):
            continue
        yield key, cast(list[Any], value)


def private_texts(answer: Json, found: set[str]) -> None:
    """Texts of the account's own user and gameUser (ids, name, comment) in an answer."""
    for model in ("user", "gameUser"):
        obj = answer.get(model)
        if isinstance(obj, dict):
            for field in PRIVATE_FIELDS:
                text = cast(Json, obj).get(field)
                if isinstance(text, (str, int)) and len(str(text)) >= 2:
                    found.add(str(text))


def digest(value: Any) -> str:
    """Short checksum of a JSON value, independent of key order."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def quest_digest(quest: Json) -> str:
    return digest({k: v for k, v in quest.items() if k not in QUEST_DRIFT})


class WebData:
    """Game data found in a web cache: web files, game lists, quests and chapters."""

    def __init__(self) -> None:
        self.web: dict[str, bytes] = {}  # path: newest body
        self.lists: dict[str, dict[str, Any]] = {}  # name: {digest: entry}
        self.quests: dict[int, Json] = {}
        self.chapters: dict[int, Json] = {}
        self.private: set[str] = set()


def read_web_cache(folder: Path) -> WebData:
    data = WebData()
    cache = Cache(folder)
    for path, _, body in server_answers(cache):
        if path.startswith("web/"):
            data.web[path] = body  # oldest first, so the newest stays
            continue
        if not path.startswith("api/"):
            continue
        try:
            answer = json.loads(body)
        except ValueError:
            continue
        if not isinstance(answer, dict):
            continue
        answer = cast(Json, answer)
        private_texts(answer, data.private)
        collect_objects(answer, data.quests, data.chapters)
        if path.startswith("api/page/"):
            for name, entries in game_lists(answer):
                by_digest = data.lists.setdefault(name, {})
                for item in entries:
                    by_digest[digest(item)] = item
    return data


def read_known(path: Path) -> Json:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        known = json.load(file)
    if not isinstance(known, dict) or cast(Json, known).get("format") != KNOWN_FORMAT:
        sys.exit(f"{path} is not a list of known web data")
    return cast(Json, known)


def known_web_data(web_roots: list[Path], lists: dict[str, list[Any]], quests: dict[int, Json],
                   chapters: dict[int, Json]) -> Json:
    """The maintainer's list (cgls contrib pack): checksums only, no content."""
    web: dict[str, str] = {}
    for root in web_roots:
        for folder, _, names in os.walk(root):
            for name in names:
                full = Path(folder) / name
                web.setdefault("web/" + full.relative_to(root).as_posix(), sha256(full))
    return {
        "format": KNOWN_FORMAT,
        "web": web,
        "lists": {name: sorted({digest(item) for item in items}) for name, items in lists.items()},
        "quests": {str(k): quest_digest(v) for k, v in quests.items()},
        "chapters": {str(k): digest(v) for k, v in chapters.items()},
    }


class NewWebData:
    """What a web cache has that the maintainer's list does not."""

    def __init__(self) -> None:
        self.web: dict[str, bytes] = {}
        self.lists: dict[str, list[Any]] = {}
        self.quests: dict[int, Json] = {}
        self.chapters: dict[int, Json] = {}
        self.changed_quests = 0
        self.changed_chapters = 0
        self.private_left_out = 0

    def count(self) -> int:
        return len(self.web) + sum(len(v) for v in self.lists.values()) + len(self.quests) + len(self.chapters)


def holds_private(value: bytes, private: set[str]) -> bool:
    return any(text.encode("utf-8") in value for text in private)


def compare_web(data: WebData, known: Json) -> NewWebData:
    new = NewWebData()
    known_web: dict[str, str] = known["web"]
    for path, body in sorted(data.web.items()):
        if known_web.get(path) == hashlib.sha256(body).hexdigest():
            continue
        if holds_private(body, data.private):
            new.private_left_out += 1
        else:
            new.web[path] = body
    known_lists: dict[str, list[str]] = known["lists"]
    for name, by_digest in sorted(data.lists.items()):
        have = set(known_lists.get(name, []))
        for key, item in by_digest.items():
            if key in have:
                continue
            if holds_private(json.dumps(item, ensure_ascii=False).encode("utf-8"), data.private):
                new.private_left_out += 1
            else:
                new.lists.setdefault(name, []).append(item)
    for found, known_ids, target, kind, check in (
        (data.quests, known["quests"], new.quests, "quests", quest_digest),
        (data.chapters, known["chapters"], new.chapters, "chapters", digest),
    ):
        for key, obj in sorted(found.items()):
            old = cast(dict[str, str], known_ids).get(str(key))
            if old == check(obj):
                continue
            if holds_private(json.dumps(obj, ensure_ascii=False).encode("utf-8"), data.private):
                new.private_left_out += 1
                continue
            target[key] = obj
            if old is not None and kind == "quests":
                new.changed_quests += 1
            elif old is not None:
                new.changed_chapters += 1
    return new


def copy_web_cache(source: Path, temp: str) -> Path:
    """A copy to read from, so the files stay consistent even if the game is open."""
    copy = Path(temp) / "Cache"
    shutil.copytree(source, copy)
    return copy


# Captures -----------------------------------------------------------------------------------------
# Recordings of the game's traffic made with mitmproxy (.flows files), read without mitmproxy:
# a .flows file is a sequence of tnetstrings, one dictionary per call.
# Documented for contributors in README.txt ("RECORDINGS") since 0.2.0.

# Calls left out completely: chat (free text of other players), device reports, login and account
# changes (tokens, passwords), payments and subscriptions, and SNS links.
CAPTURE_SKIP = ("/api/chat/", "/api/system/", "/api/auth/", "/api/account/", "/api/user/set/password",
                "/api/user/integrate", "/api/user/dmm/", "/api/sns/", "/api/subscription/", "/api/money/order",
                "/api/money/dmm/", "/api/money/buy", "/api/money/cancel", "/api/debug/")
# Fields that identify a person (the player or someone else): masked wherever they appear, and an
# object holding one is a person, whose texts (PERSON_TEXT) are masked too.
PERSON_KEYS = {"snsUserId", "userId", "gameUserId", "playerId", "viewerId", "memberId", "friendId", "guildId",
               "guildMemberId", "roomId", "transferId"}
PERSON_TEXT = {"name", "playerName", "userName", "comment", "guildName", "introduction", "message", "leaderName"}
# The account's own objects: also their id.
ACCOUNT_OBJECTS = {"user", "gameUser", "closedUser"}
MASKED = "MASKED"


def tnet_load(data: bytes, pos: int) -> tuple[Any, int]:
    """One tnetstring value at pos: (value, position after it)."""
    colon = data.index(b":", pos)
    start = colon + 1
    end = start + int(data[pos:colon])
    payload, kind = data[start:end], data[end:end + 1]
    after = end + 1
    if kind == b",":
        return payload, after
    if kind == b";":
        return payload.decode("utf-8"), after
    if kind == b"#":
        return int(payload), after
    if kind == b"^":
        return float(payload), after
    if kind == b"!":
        return payload == b"true", after
    if kind == b"~":
        return None, after
    if kind == b"]":
        items: list[Any] = []
        p = 0
        while p < len(payload):
            item, p = tnet_load(payload, p)
            items.append(item)
        return items, after
    if kind == b"}":
        table: Json = {}
        p = 0
        while p < len(payload):
            key, p = tnet_load(payload, p)
            value, p = tnet_load(payload, p)
            table[key.decode("utf-8") if isinstance(key, bytes) else str(key)] = value
        return table, after
    raise ValueError(f"unknown tnetstring type {kind!r}")


def read_flows(path: Path) -> Iterator[Json]:
    data = path.read_bytes()
    pos = 0
    while pos < len(data):
        flow, pos = tnet_load(data, pos)
        if isinstance(flow, dict):
            yield cast(Json, flow)


def text(value: Any) -> str:
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value or "")


def header(message: Json, name: str) -> str:
    items = cast(list[list[Any]], message.get("headers") or [])
    for item in items:
        if text(item[0]).lower() == name:
            return text(item[1])
    return ""


def message_json(message: Json) -> Any:
    """The JSON body of a request or response, or None."""
    raw = message.get("content")
    if not isinstance(raw, bytes) or not raw:
        return None
    encoding = header(message, "content-encoding").lower()
    try:
        if encoding == "br":
            if brotli_decompress is None:
                return None
            raw = brotli_decompress(raw)
        elif encoding in ("gzip", "deflate"):
            raw = decode(raw)
        return json.loads(raw.decode("utf-8"))
    except (ValueError, OSError):
        return None


def mask(value: Any, account: bool = False) -> Any:
    """A copy of a JSON value with every person's ids and texts masked."""
    if isinstance(value, dict):
        obj = cast(Json, value)
        person = account or any(k in PERSON_KEYS for k in obj)
        out: Json = {}
        for k, v in obj.items():
            if k in PERSON_KEYS or (person and k in PERSON_TEXT) or (account and k == "id"):
                out[k] = MASKED
            else:
                out[k] = mask(v, k in ACCOUNT_OBJECTS)
        return out
    if isinstance(value, list):
        return [mask(v) for v in cast(list[Any], value)]
    return value


def mask_query(query: str) -> str:
    parts: list[str] = []
    for part in query.split("&"):
        name, sep, _ = part.partition("=")
        parts.append(f"{name}={MASKED}" if sep and name in PERSON_KEYS else part)
    return "&".join(parts)


class Capture:
    """One recording, exported: files by name, and what was left out."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.files: dict[str, str] = {}
        self.skipped = 0
        self.private_left_out = 0


def export_flows(path: Path) -> Capture:
    """The game's API calls of a recording: bodies only, never headers, every person masked."""
    capture = Capture(path.stem)
    calls: list[tuple[str, str, Any, Any]] = []
    private: set[str] = set()
    for flow in read_flows(path):
        request, response = flow.get("request"), flow.get("response")
        if flow.get("type") != "http" or not isinstance(request, dict) or not isinstance(response, dict):
            continue
        request, response = cast(Json, request), cast(Json, response)
        host = text(request.get("authority")) or header(request, "host") or text(request.get("host"))
        full = text(request.get("path"))
        api_path, _, query = full.partition("?")
        if host.split(":")[0] != HOST or not api_path.startswith("/api/"):
            continue
        if api_path.startswith(CAPTURE_SKIP):
            capture.skipped += 1
            continue
        answer: Any = message_json(response)
        sent: Any = message_json(request) if request.get("content") else None
        found: Any = answer
        if isinstance(found, dict):
            private_texts(cast(Json, found), private)
        calls.append((api_path, query, sent, answer))
    for count, (api_path, query, sent, answer) in enumerate(calls, 1):
        name = f"{count:02d}_" + api_path[5:].replace("/", "_")
        pairs: list[tuple[str, Any]] = [("request", mask(sent)), ("response", mask(answer))]
        for kind, data in pairs:
            if kind == "request" and data is None and not query:
                continue
            if kind == "request" and query:
                data = {"query": mask_query(query), "body": data}
            body = json.dumps(data, ensure_ascii=False, indent=1)
            if holds_private(body.encode("utf-8"), private):
                capture.private_left_out += 1
                continue
            capture.files[f"{name}.{kind}.json"] = body
    return capture


# Report and package -------------------------------------------------------------------------------


def plain_report(rows: list[Row] | None, new: NewWebData | None, notes: list[str],
                 captures: list[Capture] | None = None) -> str:
    lines = [f"Lost Stories game data, collected {datetime.date.today().isoformat()}"
             f" (collect_game_data {__version__})", ""]
    if rows is None:
        lines.append("Game files: not compared.")
    else:
        added = [r for r in rows if r[0] == "added"]
        changed = [r for r in rows if r[0] == "changed"]
        size = sum(r[3] for r in added + changed) / 1048576
        lines.append(f"Game files: {len(added)} the maintainer does not have, {len(changed)} that differ"
                     f" ({size:,.1f} MB). The list of every file is in report.tsv.")
    if new is None:
        lines.append("Web cache: not read.")
    else:
        lines.append(f"Web cache: {new.count()} new or changed items.")
        lines.append(f"  web app files: {len(new.web)}")
        for name, items in sorted(new.lists.items()):
            lines.append(f"  {name}: {len(items)} entries")
        lines.append(f"  quests: {len(new.quests)} ({new.changed_quests} of them changed)")
        for key, quest in sorted(new.quests.items()):
            lines.append(f"    {key} {quest.get('name', '')}")
        lines.append(f"  chapters: {len(new.chapters)} ({new.changed_chapters} of them changed)")
        if new.private_left_out:
            lines.append(f"  left out because they contain text of your own account: {new.private_left_out}")
    for capture in captures or []:
        lines.append(f"Recording {capture.name}: {len(capture.files)} files, {capture.skipped} calls left out"
                     " (chat, payments, login, device reports)")
        if capture.private_left_out:
            lines.append(f"  left out because they contain text of your own account: {capture.private_left_out}")
    lines += [""] + notes
    return "\n".join(lines) + "\n"


def write_package(path: Path, report: str, report_tsv: Path | None, rows: list[Row] | None,
                  new: NewWebData | None, captures: list[Capture] | None = None, lists: list[Path | None] | None = None) -> None:
    """`lists`: the maintainer's lists compared against, named in about.json."""
    about = {"version": __version__, "collected": datetime.date.today().isoformat(),
             "lists": [p.name for p in lists or [] if p is not None]}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        archive.writestr("about.json", json.dumps(about))
        archive.writestr("report.txt", report)
        for capture in captures or []:
            for name, body in capture.files.items():
                archive.writestr(f"captures/{capture.name}/{name}", body)
        if report_tsv is not None:
            archive.write(report_tsv, "report.tsv")
        for _, area, rel, _, _, full in rows or []:
            if full is not None:
                archive.write(full, f"game/{area}/{rel}", zipfile.ZIP_STORED)
        if new is not None:
            for web_path, body in new.web.items():
                archive.writestr(web_path, body)
            for name, items in new.lists.items():
                archive.writestr(f"lists/{name}.json", json.dumps(items, ensure_ascii=False))
            if new.quests:
                archive.writestr("quests/quests.json", json.dumps({str(k): v for k, v in new.quests.items()}, ensure_ascii=False))
            if new.chapters:
                archive.writestr("quests/chapters.json", json.dumps({str(k): v for k, v in new.chapters.items()}, ensure_ascii=False))


# Restore a complete backup ---------------------------------------------------------------------------


def sha256_of(path: Path) -> str:
    """The SHA-256 of a file, read in blocks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(16 * 1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def backup(output: Path, game: Path) -> None:
    """Pack the game content (see included()) into 4 GiB 7z volumes plus a .sha256 list, and test them."""
    sevenzip = shutil.which("7z")
    if sevenzip is None:
        sys.exit("7-Zip is needed (the command 7z was not found); install it from https://www.7-zip.org/")
    roots = default_roots(game)
    missing = [str(root) for root in roots.values() if not root.is_dir()]
    if missing:
        sys.exit("folder not found: " + ", ".join(missing))
    output = output.resolve()
    if any(output == root.resolve() or root.resolve() in output.parents for root in roots.values()):
        sys.exit("the backup folder must not be inside a game folder")
    stem = f"codegeass-complete-{datetime.date.today().isoformat()}"
    if any(output.glob(stem + ".*")):
        sys.exit(f"{stem} exists in {output} already; choose another folder or delete it")
    output.mkdir(parents=True, exist_ok=True)
    print("Close the game and the DMM Game Player first: open files cannot be packed.")
    # 7z stores the paths as given, so the archive needs the three folders under the names the restore expects.
    # A junction per folder gives them without copying; only the junction itself is removed afterwards.
    import _winapi  # Windows only, like the rest of this script's folder handling

    stage = Path(tempfile.mkdtemp())
    try:
        lines: list[str] = []
        for area, root in roots.items():
            _winapi.CreateJunction(str(root), str(stage / area))
            for folder, _, names in os.walk(root):
                relative = Path(folder).relative_to(root)
                lines += [str(Path(area) / relative / name) for name in names
                          if included(area, (relative / name).as_posix())]
        list_file = stage / "files.txt"
        list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"packing {len(lines)} files into {output / stem}.7z.001 ... (about 25 GB, this takes a while)")
        pack = subprocess.run([sevenzip, "a", "-t7z", "-mx=1", "-mmt=on", "-v4g", "-sccUTF-8", "-scsUTF-8",
                               str(output / (stem + ".7z")), "@files.txt"], cwd=stage, check=False)
        if pack.returncode != 0:
            sys.exit(f"packing failed (7z exit code {pack.returncode}); the game was not changed")
    finally:
        for area in roots:
            if (stage / area).exists():
                os.rmdir(stage / area)
        list_file_path = stage / "files.txt"
        if list_file_path.exists():
            list_file_path.unlink()
        stage.rmdir()
    first_volume = output / (stem + ".7z.001")
    print("testing the archive")
    if subprocess.run([sevenzip, "t", "-sccUTF-8", "-scsUTF-8", str(first_volume)], check=False).returncode != 0:
        sys.exit("the test of the new archive failed; do not use it")
    (output / (stem + ".sha256")).write_text(
        "".join(f"{sha256_of(volume).upper()}  {volume.name}\n" for volume in sorted(output.glob(stem + ".7z.*"))),
        encoding="utf-8")
    print(f"done: {first_volume} and {stem}.sha256. Hand out all volumes and the .sha256 file together.")


def verify_volumes(first_volume: Path) -> bool:
    """Check every volume against the .sha256 list beside them; False if there is no list."""
    list_path = first_volume.with_name(first_volume.name.split(".7z")[0] + ".sha256")
    if not list_path.is_file():
        return False
    for line in list_path.read_text(encoding="utf-8").splitlines():
        expected, _, name = line.partition("  ")
        volume = first_volume.with_name(name.strip())
        print(f"checking {volume.name}")
        if sha256_of(volume).lower() != expected.strip().lower():
            sys.exit(f"{volume.name} is damaged (its SHA-256 differs from {list_path.name}); download it again")
    return True


def restore(first_volume: Path, game: Path) -> None:
    """Unpack a complete backup (codegeass-complete-*.7z.001) into new folders, replacing nothing."""
    sevenzip = shutil.which("7z")
    if sevenzip is None:
        sys.exit("7-Zip is needed (the command 7z was not found); install it from https://www.7-zip.org/")
    if not first_volume.is_file():
        sys.exit(f"archive not found: {first_volume}")
    targets = {INSTALL: game.resolve(), **{area: root for area, root in default_roots(game).items() if area != INSTALL}}
    existing = [str(target) for target in targets.values() if target.exists()]
    if existing:
        sys.exit("these folders exist already, rename or move them first: " + ", ".join(existing))
    print("SHA-256 of the volumes checked" if verify_volumes(first_volume) else "no .sha256 list beside the archive: volumes not checked")
    # The staging folder sits next to the big download folders, so moving them is a rename.
    staging = locallow() / "lost-stories-restore"
    if staging.exists():
        sys.exit(f"{staging} exists from an earlier restore; delete it first")
    staging.mkdir(parents=True)
    print(f"unpacking into {staging} (about 29 GB, this takes a while)")
    result = subprocess.run([sevenzip, "x", "-y", "-sccUTF-8", "-scsUTF-8", f"-o{staging}", str(first_volume)], check=False)
    if result.returncode != 0 or not all((staging / area).is_dir() for area in targets):
        sys.exit(f"unpacking failed (7z exit code {result.returncode}); nothing was moved, the files are in {staging}")
    for area, target in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(staging / area), str(target))
        print(f"restored {target}")
    staging.rmdir()
    print("done. Start the game only through the offline server's launcher, never from the DMM Game Player.")


# Your own data: a separate private backup -------------------------------------------------------

REGISTRY_KEY = "HKCU\\Software\\dmm\\ロススト"
# In the downloads folder: the web view's browser profile (cookies, session) is private; the logs optionally.
PRIVATE_ITEMS = ("Vuplex.WebView",)
LOG_ITEMS = ("Player.log", "Player-prev.log", "backtrace", "Unity")
ZIP_FILES = "files/ロススト/"
ZIP_REGISTRY = "registry/dmm-ロススト.reg"
PRIVATE_README = """PRIVATE: this file holds your own game data (your account's session and its key).
Never send it to anyone. The collector's send-me.zip does not contain any of it.

files/     the game's web view profile (and logs, if you asked for them), from
           AppData\\LocalLow\\dmm\\ロススト
registry/  the game's saved settings and account key (HKCU\\Software\\dmm\\ロススト)

Put it back with: uv run collect_game_data.py --restore-personal <this zip>
"""


def downloads_root() -> Path:
    """The game's download folder under LocalLow, which also holds the player's own data."""
    return locallow() / "dmm" / "ロススト"


def registry_key_exists() -> bool:
    """True if the game's registry key is there."""
    return subprocess.run(["reg", "query", REGISTRY_KEY], capture_output=True, check=False).returncode == 0


def backup_personal(output: Path, with_logs: bool) -> None:
    """Pack the player's own data (web view profile, account registry key, optionally logs) into one private zip."""
    root = downloads_root()
    names = PRIVATE_ITEMS + (LOG_ITEMS if with_logs else ())
    items = [root / name for name in names if (root / name).exists()]
    output = output.resolve()
    if (output / "send-me.zip").exists():
        sys.exit("this folder holds a send-me.zip; use another folder so the private backup is not shared by accident")
    if output == root.resolve() or root.resolve() in output.parents:
        sys.exit("the backup folder must not be inside the game's download folder")
    target = output / f"my-private-data-{datetime.date.today().isoformat()}.zip"
    if target.exists():
        sys.exit(f"{target} exists already; delete or move it first")
    temp = Path(tempfile.mkdtemp())
    try:
        registry_file = temp / "registry.reg"
        exported = subprocess.run(["reg", "export", REGISTRY_KEY, str(registry_file), "/y"],
                                  capture_output=True, check=False).returncode == 0
        if not exported:
            print(f"no registry key {REGISTRY_KEY} found, continuing without it")
        if not items and not exported:
            sys.exit("nothing to back up: no web view profile and no registry key found")
        print("Close the game and the DMM Game Player first: open files cannot be read.")
        output.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        try:
            with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("README-PRIVATE.txt", PRIVATE_README)
                if exported:
                    archive.write(registry_file, ZIP_REGISTRY)
                for item in items:
                    for path in [item] if item.is_file() else [p for p in item.rglob("*") if p.is_file()]:
                        archive.write(path, ZIP_FILES + path.relative_to(root).as_posix())
        except OSError as error:
            partial.unlink(missing_ok=True)
            sys.exit(f"could not read {error.filename}: close the game and the DMM Game Player and try again")
        partial.replace(target)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    print(f"done: {target}\nKeep it private. Never send it to anyone; only send-me.zip is for the maintainer.")


def restore_personal(archive: Path) -> None:
    """Put a private backup (from backup_personal) back: its folders and its registry key, replacing nothing."""
    if not archive.is_file():
        sys.exit(f"zip not found: {archive}")
    root = downloads_root()
    with zipfile.ZipFile(archive) as backup_zip:
        names = backup_zip.namelist()
        if "README-PRIVATE.txt" not in names:
            sys.exit("this is not a private backup made by --backup-personal")
        destinations = {name: root / name.removeprefix(ZIP_FILES) for name in names
                        if name.startswith(ZIP_FILES) and not name.endswith("/")}
        if any(root.resolve() not in destination.resolve().parents for destination in destinations.values()):
            sys.exit("the zip holds a path outside the game's folder; refusing it")
        existing = sorted({str(root / name.removeprefix(ZIP_FILES).split("/")[0]) for name in destinations if (root / name.removeprefix(ZIP_FILES).split("/")[0]).exists()})
        has_registry = ZIP_REGISTRY in names
        if has_registry and registry_key_exists():
            existing.append(REGISTRY_KEY)
        if existing:
            sys.exit("these exist already, rename, move or delete them first: " + ", ".join(existing))
        for name, destination in destinations.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with backup_zip.open(name) as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target)
        if has_registry:
            temp = Path(tempfile.mkdtemp())
            try:
                registry_file = Path(backup_zip.extract(ZIP_REGISTRY, temp))
                if subprocess.run(["reg", "import", str(registry_file)], capture_output=True, check=False).returncode != 0:
                    sys.exit("the registry key could not be imported; the folders were restored")
            finally:
                shutil.rmtree(temp, ignore_errors=True)
    print("restored your own data. Close the game and the DMM Game Player before you start the game.")


def newest(folder: Path, pattern: str) -> Path | None:
    found = sorted(folder.glob(pattern))
    return found[-1] if found else None


def main() -> None:
    # Japanese paths on a console with another code page.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--game", type=Path, help="the folder that holds ロススト.exe (default: from the DMM Game Player)")
    parser.add_argument("--manifest", type=Path, help="the maintainer's game file list (default: game-manifest-*.tsv.gz next to this script)")
    parser.add_argument("--known", type=Path, help="the maintainer's web data list (default: known-web-data-*.json.gz next to this script)")
    parser.add_argument("--cache", type=Path, help="a web cache folder to read instead of the game's")
    parser.add_argument("--out", type=Path, default=Path("lost-stories-data"), help="output folder")
    parser.add_argument("--list-only", action="store_true", help="write the reports only, pack nothing")
    parser.add_argument("--quick", action="store_true", help="trust bundle names and sizes, hash fewer files")
    parser.add_argument("--no-files", action="store_true", help="skip the game files")
    parser.add_argument("--no-cache", action="store_true", help="skip the web cache")
    parser.add_argument("--captures", type=Path, help="a folder of mitmproxy recordings (*.flows) to pack, masked")
    parser.add_argument("--backup", type=Path, metavar="FOLDER",
                        help="pack your game files into 4 GiB volumes in FOLDER (needs 7z, about 25 GB) instead of collecting")
    parser.add_argument("--backup-personal", type=Path, metavar="FOLDER",
                        help="pack your OWN data (web view profile, account registry key) into a separate private zip in FOLDER")
    parser.add_argument("--with-logs", action="store_true", help="with --backup-personal: also pack the logs and crash reports")
    parser.add_argument("--restore-personal", type=Path, metavar="ZIP",
                        help="put a private zip made by --backup-personal back (never overwrites)")
    parser.add_argument("--restore", type=Path, metavar="FIRST_VOLUME",
                        help="restore a complete backup (codegeass-complete-*.7z.001) instead of collecting; --game is the new install folder")
    parser.add_argument("--version", action="version", version=f"collect_game_data {__version__}")
    args = parser.parse_args()
    if args.with_logs and args.backup_personal is None:
        sys.exit("--with-logs only goes with --backup-personal")
    if args.backup_personal is not None:
        backup_personal(args.backup_personal, args.with_logs)
        return
    if args.restore_personal is not None:
        restore_personal(args.restore_personal)
        return
    if args.backup is not None:
        found = args.game or find_game()
        if found is None:
            sys.exit("the game folder was not found; pass it with --game \"<folder>\"")
        backup(args.backup, found)
        return
    if args.restore is not None:
        if args.game is None:
            sys.exit("--restore needs --game \"<new install folder>\", for example D:\\Games\\codegeass")
        restore(args.restore, args.game)
        return
    out: Path = args.out.resolve()
    notes: list[str] = []

    game: Path | None = args.game or find_game()
    manifest_path: Path | None = args.manifest or newest(here, "game-manifest-*.tsv.gz")
    known_path: Path | None = args.known or newest(here, "known-web-data-*.json.gz")
    roots = default_roots(game) if game else {}
    if any(out == root.resolve() or root.resolve() in out.parents for root in roots.values()):
        sys.exit("--out must not be inside a game folder")

    rows: list[Row] | None = None
    report_tsv: Path | None = None
    if args.no_files:
        notes.append("Game files skipped (--no-files).")
    elif manifest_path is None:
        notes.append("Game files skipped: the maintainer's list (game-manifest-*.tsv.gz) was not found.")
    elif game is None or not (game / "ロススト.exe").is_file():
        notes.append("Game files skipped: the game folder was not found. Pass it with --game \"<folder>\".")
    else:
        missing = [str(root) for root in roots.values() if not root.is_dir()]
        if missing:
            sys.exit("folder not found: " + ", ".join(missing))
        print("reading the game file list")
        manifest = read_manifest(manifest_path)
        print(f"comparing your game files with {len(manifest)} files in the list")
        rows = compare(manifest, roots, args.quick)

    new: NewWebData | None = None
    if args.no_cache:
        notes.append("Web cache skipped (--no-cache).")
    elif known_path is None:
        notes.append("Web cache skipped: the maintainer's list (known-web-data-*.json.gz) was not found.")
    elif brotli_decompress is None:
        notes.append("Web cache skipped: the package brotli is missing. Run this script with `uv run`,"
                     " or install it with `python -m pip install brotli`.")
    else:
        source: Path = args.cache or locallow().joinpath("dmm", "ロススト", *WEB_CACHE)
        if not (source / "data_1").is_file():
            notes.append(f"Web cache skipped: no cache found in {source}.")
        else:
            print("reading the web cache")
            temp = tempfile.mkdtemp()
            try:
                data = read_web_cache(copy_web_cache(source, temp))
            finally:
                shutil.rmtree(temp, ignore_errors=True)
            new = compare_web(data, read_known(known_path))

    captures: list[Capture] = []
    if args.captures is not None:
        recordings = sorted(Path(args.captures).glob("*.flows"))
        if not recordings:
            notes.append(f"Recordings skipped: no .flows file in {args.captures}.")
        if brotli_decompress is None:
            notes.append("Recordings: answers compressed with brotli are left out; run this script with `uv run`.")
        for recording in recordings:
            print(f"reading the recording {recording.name}")
            captures.append(export_flows(recording))

    out.mkdir(parents=True, exist_ok=True)
    if rows is not None:
        report_tsv = out / "report.tsv"
        write_report(rows, report_tsv)
    has_files = rows is not None and any(r[0] != "missing" for r in rows)
    has_data = (new is not None and new.count() > 0) or any(c.files for c in captures)
    if rows is None and new is None and not captures:
        notes.append("Nothing was compared, see the lines above.")
    elif not (has_files or has_data):
        notes.append("Nothing new to send: thank you for checking.")
    elif args.list_only:
        notes.append("Nothing packed (--list-only).")
    else:
        notes.append("Upload send-me.zip to a file hoster (for example MEGA or MediaFire) and send the link to the maintainer. Send only send-me.zip, never a my-private-data zip.")
    report = plain_report(rows, new, notes, captures)
    (out / "report.txt").write_text(report, encoding="utf-8")
    print(report)
    if (has_files or has_data) and not args.list_only:
        write_package(out / "send-me.zip", report, report_tsv, rows, new, captures, [manifest_path, known_path])
        print(f"wrote {out / 'send-me.zip'}")
    print(f"wrote {out / 'report.txt'}")


if __name__ == "__main__":
    main()
