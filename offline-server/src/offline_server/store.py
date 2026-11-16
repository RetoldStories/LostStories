"""sqlite store for accounts and their rows.

One row per account in `accounts`, keyed by the snsUserId the client sends
back in the X-User-Identity header; the `user` model is stored there as JSON
in its wire form. Every other per-account model lives in `account_rows`:
collection rows under their unique key (docs/33-actions.md), object models
such as `gameUser` under the empty key. Actions write through save_changes,
one transaction each.
"""

import json
import secrets
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from offline_server.models import User
from offline_server.wire import Json, Seed

SCHEMA = [
  """
  create table if not exists accounts (
    sns_user_id text primary key,
    viewer_id text,
    created_at text not null,
    user_json text not null
  )
  """,
  """
  create table if not exists account_rows (
    sns_user_id text not null,
    model text not null,
    row_key text not null,
    row_json text not null,
    primary key (sns_user_id, model, row_key)
  )
  """,
]
# row_key of an object model (one row per account).
OBJECT_KEY = ""
# The client starts the prologue for this state (UserInfo.DefaultPrologueState).
FIRST_TUTORIAL_ID = "OP0000"
# The account served with [login] fixed_user. Its tutorial is finished.
FIXED_SNS_USER_ID = "00000000-0000-4000-8000-000000000001"
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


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
  def __init__(self, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # One connection shared by the request threads, guarded by a lock.
    # Re-entrant, so default_user can look up and create in one step.
    self.db = sqlite3.connect(path, check_same_thread=False)
    self.lock = threading.RLock()
    with self.lock, self.db:
      for statement in SCHEMA:
        self.db.execute(statement)

  def find_user(self, sns_user_id: str | None) -> Json | None:
    """The stored `user` model, or None for a missing or unknown id."""
    if not sns_user_id:
      return None
    with self.lock:
      return self.find_user_locked(sns_user_id)

  def find_user_locked(self, sns_user_id: str) -> Json | None:
    row = self.db.execute(
      "select user_json from accounts where sns_user_id = ?", (sns_user_id,)
    ).fetchone()
    return json.loads(row[0]) if row else None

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
    with self.lock, self.db:
      self.db.execute(
        "insert into accounts values (?, ?, ?, ?)",
        (user["snsUserId"], viewer_id, created, json.dumps(user)),
      )
    return user

  def load_rows(self, sns_user_id: str, model: str) -> list[Json]:
    """The stored rows of a collection model, in the order first stored."""
    with self.lock:
      cursor = self.db.execute(
        "select row_json from account_rows"
        " where sns_user_id = ? and model = ? and row_key != ? order by rowid",
        (sns_user_id, model, OBJECT_KEY),
      )
      return [json.loads(row[0]) for row in cursor]

  def load_object(self, sns_user_id: str, model: str) -> Json | None:
    """A stored object model (`user` included), or None."""
    with self.lock:
      if model == "user":
        return self.find_user_locked(sns_user_id)
      row = self.db.execute(
        "select row_json from account_rows"
        " where sns_user_id = ? and model = ? and row_key = ?",
        (sns_user_id, model, OBJECT_KEY),
      ).fetchone()
      return json.loads(row[0]) if row else None

  def save_changes(
    self,
    sns_user_id: str,
    objects: dict[str, Json],
    rows: dict[str, dict[str, Json]],
    deleted: dict[str, list[str]],
  ) -> None:
    """Write one action's changes in one transaction.

    objects: {model: object}; rows: {model: {key: row}};
    deleted: {model: [keys]}. Keys are stored as text.
    """
    upsert = (
      "insert into account_rows values (?, ?, ?, ?)"
      " on conflict (sns_user_id, model, row_key)"
      " do update set row_json = excluded.row_json"
    )
    with self.lock, self.db:
      for model, obj in objects.items():
        if model == "user":
          self.db.execute(
            "update accounts set user_json = ? where sns_user_id = ?",
            (json.dumps(obj), sns_user_id),
          )
        else:
          self.db.execute(
            upsert, (sns_user_id, model, OBJECT_KEY, json.dumps(obj))
          )
      for model, by_key in rows.items():
        for key, row in by_key.items():
          self.db.execute(
            upsert, (sns_user_id, model, str(key), json.dumps(row))
          )
      for model, keys in deleted.items():
        for key in keys:
          self.db.execute(
            "delete from account_rows"
            " where sns_user_id = ? and model = ? and row_key = ?",
            (sns_user_id, model, str(key)),
          )

  def fixed_user(self, seed: Seed | None = None) -> Json:
    """The fixed account for [login] fixed_user, created on first use.

    Its tutorial is finished. seed(user) returns (objects, rows) for
    save_changes and fills the new account (seed.minimal_account).
    """
    with self.lock:
      user = self.find_user_locked(FIXED_SNS_USER_ID)
      if user is None:
        user = self.create_user(sns_user_id=FIXED_SNS_USER_ID, tutorial_id=None)
        if seed:
          objects, rows = seed(user)
          self.save_changes(FIXED_SNS_USER_ID, objects, rows, {})
      return user

  def delete_account(self, sns_user_id: str) -> None:
    """Remove an account and all its rows."""
    with self.lock, self.db:
      self.db.execute(
        "delete from account_rows where sns_user_id = ?", (sns_user_id,)
      )
      self.db.execute(
        "delete from accounts where sns_user_id = ?", (sns_user_id,)
      )
