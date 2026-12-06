"""Read copies of the web view's cache, and what in its answers is game data.

A copy of the contributor script's rules (contrib/collect_game_data.py), which has to stay one standalone file: the cache
reader (Chromium's block-file cache), the account-data rules and the quest
and chapter collector. tests/test_prepare.py checks that both agree.
"""

import gzip
import hashlib
import json
import os
import re
import struct
import zlib
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, cast

import brotli  # pyright: ignore[reportMissingTypeStubs] (a C extension without types)

from offline_server.wire import Json

# The game's host, and what in its answers is account data.
HOST = "app.lost-stories.net"
# ("received...": what the account has received, e.g. receivedLoginBonusTotalList.)
ACCOUNT_DATA = re.compile(
  r"^(user|closedUser|gameUser|guild|unapproved|deleted|floating|present|room|itemRequest|received)",
  re.IGNORECASE,
)
ACCOUNT_FIELD = re.compile(
  r'"(guildMemberId|memberId|userId|gameUserId|viewerId|friendId|playerName|myPageCard|ownFlag)"'
)
QUEST_KEYS = ("questId", "questType")
CHAPTER_KEYS = ("chapterId", "chapterType", "chapterNo")

# Chromium's block-file cache (the web view's format).
BLOCK_SIZES = {2: 256, 3: 1024, 4: 4096}
HEADER_SIZE = 8192
# Answers larger than this are not read.
MAX_BODY = 64 * 1024 * 1024

# (url, created, the four stream sizes, the four stream addresses)
type Entry = tuple[
  str, int, tuple[int, int, int, int], tuple[int, int, int, int]
]

# What the decoders raise on a body they cannot read (gzip: an OSError).
DECODE_ERRORS = (
  cast(type[Exception], brotli.error),  # pyright: ignore[reportUnknownMemberType]
  OSError,
  EOFError,
  zlib.error,
)
brotli_decompress = cast(Callable[[bytes], bytes], brotli.decompress)  # pyright: ignore[reportUnknownMemberType]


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
      name = f"f_{addr & 0x0FFFFFFF:06x}"
      with open(os.path.join(self.folder, name), "rb") as file:
        return file.read(size)
    name = f"data_{(addr >> 16) & 0xFF}"
    if name not in self.blocks:
      with open(os.path.join(self.folder, name), "rb") as file:
        self.blocks[name] = file.read()
    start = HEADER_SIZE + (addr & 0xFFFF) * BLOCK_SIZES[kind]
    return self.blocks[name][start : start + size]

  def entries(self) -> Iterator[Entry]:
    with open(os.path.join(self.folder, "data_1"), "rb") as file:
      data = file.read()
    for start in range(HEADER_SIZE, len(data) - 255, 256):
      entry = data[start : start + 256]
      created: int = struct.unpack_from("<Q", entry, 24)[0]
      key_len: int
      long_key: int
      key_len, long_key = struct.unpack_from("<iI", entry, 32)
      sizes: tuple[int, int, int, int] = struct.unpack_from("<4i", entry, 40)
      addrs: tuple[int, int, int, int] = struct.unpack_from("<4I", entry, 56)
      if not created or not 0 < key_len < 8192:
        continue
      key = (
        self.read(long_key, key_len) if long_key else entry[96 : 96 + key_len]
      )
      match = re.search(rb"https?://[^\s\x00]+", key)
      if match:
        yield match.group().decode("ascii", "ignore"), created, sizes, addrs


def decode(body: bytes) -> bytes:
  """The body as the server meant it: brotli, gzip or deflate undone."""
  for function in (brotli_decompress, gzip.decompress, zlib.decompress):
    try:
      return function(body)
    except DECODE_ERRORS:
      continue
  return body


def host_path(url: str) -> str | None:
  """The path after the game's host (without the query), or None."""
  clean = url.split("?")[0]
  if HOST + "/" not in clean:
    return None
  return clean.split(HOST + "/", 1)[1]


def keep_largest(found: dict[int, Json], key: int, obj: Json) -> None:
  """Of two objects with one id, the one with more fields wins, then the
  later one."""
  if len(obj) >= len(found.get(key, {})):
    found[key] = obj


def collect_objects(
  value: Any, quests: dict[int, Json], chapters: dict[int, Json]
) -> None:
  """Quest and chapter objects anywhere in an answer (only the objects,
  never the rows around them)."""
  if isinstance(value, dict):
    obj = cast(Json, value)
    if all(key in obj for key in QUEST_KEYS):
      keep_largest(quests, obj["questId"], obj)
    if all(key in obj for key in CHAPTER_KEYS):
      keep_largest(chapters, obj["chapterId"], obj)
    for key, item in obj.items():
      # battle.questData has the quest's id and type but is not the quest
      # (no area, cost or requirement), and has more fields than some.
      if key != "battle":
        collect_objects(item, quests, chapters)
  elif isinstance(value, list):
    for item in cast(list[Any], value):
      collect_objects(item, quests, chapters)


def digest(value: Any) -> str:
  """Short checksum of a JSON value, independent of key order."""
  text = json.dumps(
    value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
  )
  return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
