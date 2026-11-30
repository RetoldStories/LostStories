"""The server's database ([database] in server.toml): the accounts, and our
changes on top of the defaults (rules/ and the saved master lists).

The defaults are read-only: the rules in rules/ (tracked) and the game's
data saved locally. The database holds only what differs from them or exists
nowhere locally: accounts, rule values we changed, changed pilots and KMFs.
An empty database means the defaults. The server talks to it through
Database, so the storage can change (files today, SQL later) without
touching the code that uses it.

kind "files", one folder:
  accounts/<snsUserId>.json   one file per account (store.py)
  rules/<topic>.toml          changed rule values only, e.g. stamina.toml
                              with just money_daily_limit = 50
  pilots/<cardId>.toml        changed fields of one pilot (cardList)
  kmfs/<id>.toml              changed fields of one KMF variant
                              (knightmareFrameCustomizeList)
"""

import tomllib
from pathlib import Path
from typing import Protocol

from offline_server.store import Store

# Kinds of changed master entries: (folder, master list, id field)
ENTRY_KINDS = {
  "pilots": ("cardList", "cardId"),
  "kmfs": ("knightmareFrameCustomizeList", "knightmareFrameCustomizeId"),
}

type Table = dict[str, object]


class Overrides:
  """Our changes, as read from the database."""

  def __init__(self) -> None:
    # Topic (gacha, training, ...): the changed values, nested as the rules.
    self.rules: dict[str, Table] = {}
    # Entry kind (pilots, kmfs): id: changed fields.
    self.entries: dict[str, dict[int, Table]] = {k: {} for k in ENTRY_KINDS}
    # Where each change came from, for messages: (kind or topic, id) -> place
    self.sources: dict[tuple[str, int | None], str] = {}


class Database(Protocol):
  accounts: Store

  def overrides(self) -> Overrides:
    """Our changes; ValueError naming the place of a broken one."""
    ...

  def version(self) -> object:
    """Changes whenever the changes do (compared, never read)."""
    ...


class FileDatabase:
  def __init__(self, folder: Path) -> None:
    self.folder = Path(folder)
    self.accounts = Store(self.folder / "accounts")

  def files(self) -> list[Path]:
    out = sorted((self.folder / "rules").glob("*.toml"))
    for kind in ENTRY_KINDS:
      out += sorted((self.folder / kind).glob("*.toml"))
    return out

  def version(self) -> object:
    out: list[tuple[str, int]] = []
    for path in self.files():
      try:
        out.append((str(path), path.stat().st_mtime_ns))
      except FileNotFoundError:
        pass
    return out

  def overrides(self) -> Overrides:
    out = Overrides()
    for path in sorted((self.folder / "rules").glob("*.toml")):
      topic = path.stem.replace("-", "_")
      out.rules[topic] = read_toml(path)
      out.sources[(topic, None)] = str(path)
    for kind in ENTRY_KINDS:
      for path in sorted((self.folder / kind).glob("*.toml")):
        if not path.stem.isdigit():
          raise ValueError(f"{path}: the file name must be the id")
        out.entries[kind][int(path.stem)] = read_toml(path)
        out.sources[(kind, int(path.stem))] = str(path)
    return out


def read_toml(path: Path) -> Table:
  try:
    with open(path, "rb") as f:
      return tomllib.load(f)
  except tomllib.TOMLDecodeError as e:
    raise ValueError(f"{path}: {e}") from None


def open_database(kind: str, path: Path) -> Database:
  if kind == "files":
    return FileDatabase(path)
  raise ValueError(f"unknown database kind {kind!r}")
