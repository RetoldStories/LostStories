"""File store for accounts and their rows: one JSON file per account.

<folder>/<snsUserId>.json, keyed by the snsUserId the client sends back in the
X-User-Identity header (only letters, digits and dashes are accepted, so an id
never leaves the folder). A file holds the wire form of every model, so it can
be read and edited by hand, also while the server runs (a changed file is read
again):

  {"snsUserId": ..., "viewerId": ..., "createdAt": ...,
   "objects": {"user": {...}, "gameUser": {...}, ...},
   "rows": {"userCardList": {"<unique key>": {...}, ...}, ...}}

Object models such as `user` and `gameUser` are in `objects`; collection rows
are in `rows` under their unique key as text (docs/33-actions.md), in the
order first stored. Actions write through save_changes: the whole file is
written to a temporary file and then replaces the old one, so a failed write
never leaves half an account.
"""

import copy
import json
import os
import re
import secrets
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from offline_server.models import User
from offline_server.wire import Json, Seed

# The client starts the prologue for this state (UserInfo.DefaultPrologueState).
FIRST_TUTORIAL_ID = "OP0000"
# The account served with [login] fixed_user. Its tutorial is finished.
FIXED_SNS_USER_ID = "00000000-0000-4000-8000-000000000001"
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
# Account ids that may name a file (the game's are UUIDs).
ACCOUNT_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")


# The real server answers in Japan time (+09:00 in every captured time), and
# the client relies on it: some screens take the date part of a server time
# and add "T00:00:00+09:00" to get today's start (ApCurePopupView.js).
JAPAN = timezone(timedelta(hours=9), "JST")


def now() -> str:
  """Server time in the wire format, e.g. 2026-11-08T21:00:00.000000+09:00."""
  return datetime.now(JAPAN).isoformat(timespec="microseconds")


def new_row_id() -> str:
  """A 26-character ULID-like id, the format of the game's row ids."""
  value = (int(time.time() * 1000) << 80) | secrets.randbits(80)
  return "".join(CROCKFORD[(value >> (5 * i)) & 31] for i in range(25, -1, -1))


class Store:
  def __init__(self, folder: str | Path) -> None:
    self.folder = Path(folder)
    self.folder.mkdir(parents=True, exist_ok=True)
    # Request threads share the store; the lock is re-entrant, so an action
    # can hold it while it reads and writes (actions.run).
    self.lock = threading.RLock()
    # snsUserId: (file modification time, account), to skip unchanged files.
    self.cache: dict[str, tuple[int, Json]] = {}

  def path(self, sns_user_id: str) -> Path | None:
    if not ACCOUNT_ID.match(sns_user_id):
      return None
    return self.folder / f"{sns_user_id}.json"

  def read(self, sns_user_id: str) -> Json | None:
    """The account file's content, or None for a missing or unknown id."""
    path = self.path(sns_user_id)
    if path is None:
      return None
    try:
      mtime = path.stat().st_mtime_ns
    except FileNotFoundError:
      self.cache.pop(sns_user_id, None)
      return None
    cached = self.cache.get(sns_user_id)
    if cached and cached[0] == mtime:
      return cached[1]
    account: Json = json.loads(path.read_text(encoding="utf-8"))
    self.cache[sns_user_id] = (mtime, account)
    return account

  def write(self, sns_user_id: str, account: Json) -> None:
    path = self.path(sns_user_id)
    if path is None:
      raise ValueError(f"not an account id: {sns_user_id!r}")
    temp = path.with_suffix(".json.tmp")
    temp.write_text(
      json.dumps(account, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    os.replace(temp, path)
    self.cache[sns_user_id] = (path.stat().st_mtime_ns, account)

  def find_user(self, sns_user_id: str | None) -> Json | None:
    """The stored `user` model, or None for a missing or unknown id."""
    if not sns_user_id:
      return None
    with self.lock:
      return self.load_object(sns_user_id, "user")

  def create_user(
    self,
    viewer_id: str | None = None,
    platform: str = "",
    model: str = "",
    os: str = "",
    sns_user_id: str | None = None,
    tutorial_id: str | None = FIRST_TUTORIAL_ID,
  ) -> Json:
    """Store a new account (by default at the start of the prologue)."""
    created = now()
    user = User(
      id=new_row_id(),
      sns_user_id=sns_user_id or str(uuid.uuid4()),
      tutorial_id=tutorial_id,
      created_at=created,
      # Values below are guesses: the real server's defaults are unknown.
      birth_day="",
      chapter_id=1,
      part_id=1,
      external_platform="",
      identity_provider="",
      platform=platform,
      model=model,
      os=os,
      monthly_purchase=0,
      total_purchase=0,
      purchase_at="",
      relink=False,
      start_dash_campaign_expired_at="",
      start_dash_gacha_expired_at="",
      start_dash_login_bonus_expired_at="",
      transfer_id="",
    ).model_dump(by_alias=True)
    account: Json = {
      "snsUserId": user["snsUserId"],
      "viewerId": viewer_id,
      "createdAt": created,
      "objects": {"user": user},
      "rows": {},
    }
    with self.lock:
      self.write(user["snsUserId"], account)
    return user

  def load_rows(self, sns_user_id: str, model: str) -> list[Json]:
    """The stored rows of a collection model, in the order first stored."""
    with self.lock:
      account = self.read(sns_user_id)
      if account is None:
        return []
      rows: dict[str, Json] = account["rows"].get(model, {})
      return [copy.deepcopy(row) for row in rows.values()]

  def load_object(self, sns_user_id: str, model: str) -> Json | None:
    """A stored object model (`user` included), or None."""
    with self.lock:
      account = self.read(sns_user_id)
      if account is None:
        return None
      obj: Json | None = account["objects"].get(model)
      return copy.deepcopy(obj) if obj is not None else None

  def save_changes(
    self,
    sns_user_id: str,
    objects: dict[str, Json],
    rows: dict[str, dict[str, Json]],
    deleted: dict[str, list[str]],
  ) -> None:
    """Write one action's changes at once.

    objects: {model: object}; rows: {model: {key: row}};
    deleted: {model: [keys]}. Keys are stored as text.
    """
    with self.lock:
      account = self.read(sns_user_id)
      if account is None:
        raise KeyError(sns_user_id)
      # A copy: the cached account changes only once the file is written.
      account = copy.deepcopy(account)
      stored_objects: dict[str, Any] = account["objects"]
      stored_rows: dict[str, dict[str, Json]] = account["rows"]
      stored_objects.update(objects)
      for model, by_key in rows.items():
        target = stored_rows.setdefault(model, {})
        for key, row in by_key.items():
          target[str(key)] = row
      for model, keys in deleted.items():
        for key in keys:
          stored_rows.get(model, {}).pop(str(key), None)
      self.write(sns_user_id, account)

  def fixed_user(self, seed: Seed | None = None) -> Json:
    """The fixed account for [login] fixed_user, created on first use.

    Its tutorial is finished. seed(user) returns (objects, rows) for
    save_changes and fills the new account (seed.minimal_account).
    """
    with self.lock:
      user = self.find_user(FIXED_SNS_USER_ID)
      if user is None:
        user = self.create_user(sns_user_id=FIXED_SNS_USER_ID, tutorial_id=None)
        if seed:
          objects, rows = seed(user)
          self.save_changes(FIXED_SNS_USER_ID, objects, rows, {})
      return user

  def delete_account(self, sns_user_id: str) -> None:
    """Remove an account and all its rows."""
    with self.lock:
      path = self.path(sns_user_id)
      if path is not None:
        path.unlink(missing_ok=True)
      self.cache.pop(sns_user_id, None)
