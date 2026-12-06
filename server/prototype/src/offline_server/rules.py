"""Game rules: the defaults in rules/ ([content] rules) with our changes from
the database (database.py) on top.

One default file per topic: gacha.toml, training.toml, stamina.toml,
battle.toml, login.toml, cards.toml, fixed-user.toml. Every rule must be in them, the code has no defaults;
unknown keys are rejected. A change in the database names only the values
it changes (tables are merged key by key, anything else replaces the
default). Changed pilots and KMFs replace fields of the saved master lists
cardList and knightmareFrameCustomizeList wherever the server uses them
(master_list).

The rules are read again when a default file or a change in the database
changes on disk (refresh, called once per API request). A broken edit is
logged and the previous rules stay. Data built from the rules or the master
lists is built again through the callbacks registered with on_change.
"""

import json
import threading
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Self

from loguru import logger
from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  ValidationError,
  model_validator,
)

from offline_server.database import ENTRY_KINDS, Database, Overrides, Table
from offline_server.wire import Json

# The default rules shipped with the server.
FOLDER = Path(__file__).resolve().parents[3] / "rules"
FILES = {
  "gacha": "gacha.toml",
  "training": "training.toml",
  "stamina": "stamina.toml",
  "battle": "battle.toml",
  "login": "login.toml",
  "cards": "cards.toml",
  "fixed_user": "fixed-user.toml",
}
# Master list: entry kind (pilots, kmfs) changed in the database
CHANGED_LISTS = {name: kind for kind, (name, _) in ENTRY_KINDS.items()}

type Value = bool | int | float | str
# Changes to a master list: id: {field: new value}
type Changes = dict[int, dict[str, Value]]


class Rule(BaseModel):
  model_config = ConfigDict(extra="forbid", frozen=True)


class Lottery(Rule):
  name: str
  cards: dict[str, int]

  @model_validator(mode="after")
  def per_mille(self) -> Self:
    total = sum(self.cards.values())
    if total != 1000:
      raise ValueError(f"rates add up to {total}, not 1000")
    return self

  def wire(self) -> Json:
    """The lottery as the rates popup has it."""
    return {"displayName": self.name, "lotteryMap": dict(self.cards)}


class Rates(Rule):
  normal: Lottery
  guaranteed: Lottery
  four_stars: Lottery


class HouseBanner(Rule):
  id: int
  template: int
  rate_up: list[int]
  description: str
  # (reward code, gacha points); none: no exchange offers
  exchange: list[tuple[str, int]] = []


class DailyPull(Rule):
  """The free daily pull of a banner, as captured on banner 1001."""

  banner: int
  kind_id: int
  group_id: int
  name: str


class GachaRules(Rule):
  rates: Rates
  pickup_rate: float
  normal_four_stars: float
  duplicate_limit_break: int
  promotion_chance: float
  # Pulls kept for the history screen, per account (1 to 1000)
  history_size: int = Field(ge=1, le=1000)
  # Bonus KMFs of pilots without a captured one: cardId: knightmareFrameId
  bonus_kmfs: dict[int, int]
  daily_pulls: list[DailyPull]
  house_banners: list[HouseBanner]


class TrainingRules(Rule):
  odds: dict[str, int]
  multipliers: dict[str, float]

  @model_validator(mode="after")
  def same_grades(self) -> Self:
    if set(self.odds) != set(self.multipliers):
      raise ValueError("odds and multipliers name different grades")
    return self


class StaminaRules(Rule):
  check_period: int
  periodic_point: int
  cure_items: dict[str, int]
  money_cost: int
  money_refill_min: int
  money_daily_limit: int


class BattleRules(Rule):
  # Per mille, per enemy.
  drop_chance: int
  boost_item: str
  boost_multiplier: int
  skip_item: str
  bonds_factor: int
  retry_item: str
  retry_item_cost: int
  retry_money_cost: int
  # Daily quests: per mille per enemy, the share of each kind of item (by
  # item code prefix), and the Sakuradite one more clear costs.
  daily_drop_chance: int
  daily_drop_weights: dict[str, int]
  daily_increase_cost: int


class LoginRules(Rule):
  # The weekly login bonus patterns in the order the weeks take them.
  patterns: list[str]


class CardRules(Rule):
  experience_items: dict[str, int]
  trust_item: str
  disassemble_item: str
  trust_points_per_item: int = Field(gt=0)
  # Points a pilot at rank 1, 2, ... needs to reach the next rank
  trust_rank_points: list[int] = Field(min_length=1)
  # (from this attribute rank, experience needed per rank), in rank order
  master_rank_needed: list[tuple[int, int]] = Field(min_length=1)


class FixedUserRules(Rule):
  name: str
  rank: int
  emblem: int
  card_count: int
  kmf_count: int
  statuses: dict[str, int]
  # The quest the account has cleared up to: it and every quest it needs.
  cleared_up_to: int
  # Days the account has logged in before its first login here.
  login_day_count: int
  items: dict[str, int]


class Rules(Rule):
  gacha: GachaRules
  training: TrainingRules
  stamina: StaminaRules
  battle: BattleRules
  login: LoginRules
  cards: CardRules
  fixed_user: FixedUserRules
  pilots: Changes
  kmfs: Changes


class State:
  def __init__(self) -> None:
    self.folder = FOLDER
    self.database: Database | None = None
    self.master: Path | None = None
    self.rules: Rules | None = None
    # What the rules were read from, to notice a change.
    self.stamp: object = None
    self.listeners: list[Callable[[], None]] = []
    self.lock = threading.RLock()


STATE = State()


def stamp(folder: Path, database: Database | None) -> object:
  times: list[int | None] = []
  for name in FILES.values():
    try:
      times.append((folder / name).stat().st_mtime_ns)
    except FileNotFoundError:
      times.append(None)
  return (times, database.version() if database else None)


def merged(default: Table, change: Table) -> Table:
  """default with change on top: tables key by key, other values replaced."""
  out = dict(default)
  for key, value in change.items():
    old = out.get(key)
    if isinstance(old, dict) and isinstance(value, dict):
      out[key] = merged(old, value)  # pyright: ignore[reportUnknownArgumentType]
    else:
      out[key] = value
  return out


def read(
  folder: Path, database: Database | None = None, master: Path | None = None
) -> Rules:
  """The default rules in folder with the database's changes; ValueError
  naming the file and key of a missing or wrong value. With master, the
  pilot and KMF changes are checked against the master lists."""
  changes = database.overrides() if database else Overrides()
  unknown = sorted(set(changes.rules) - set(FILES))
  if unknown:
    raise ValueError(
      "\n".join(f"{changes.sources[(t, None)]}: no such rules" for t in unknown)
    )
  raw: dict[str, object] = {}
  for topic, name in FILES.items():
    path = folder / name
    try:
      with open(path, "rb") as f:
        default = tomllib.load(f)
    except FileNotFoundError:
      raise ValueError(f"{path}: missing") from None
    except tomllib.TOMLDecodeError as e:
      raise ValueError(f"{path}: {e}") from None
    raw[topic] = merged(default, changes.rules.get(topic, {}))
  for kind in ENTRY_KINDS:
    raw[kind] = changes.entries[kind]
  try:
    rules = Rules.model_validate(raw)
  except ValidationError as e:
    raise ValueError(
      "\n".join(
        f"{place(folder, changes, err['loc'])}: {err['msg']}"
        for err in e.errors()
      )
    ) from None
  if master is not None:
    errors: list[str] = []
    for name, kind in CHANGED_LISTS.items():
      for row_id, problem in check_changes(getattr(rules, kind), master, name):
        errors.append(f"{changes.sources[(kind, row_id)]}: {problem}")
    for card_id, problem in check_bonus_kmfs(rules.gacha.bonus_kmfs, master):
      where = place(folder, changes, ("gacha", "bonus_kmfs", card_id))
      errors.append(f"{where}: {problem}")
    if errors:
      raise ValueError("\n".join(errors))
  return rules


def place(folder: Path, changes: Overrides, loc: tuple[int | str, ...]) -> str:
  """Where a wrong value is: the default file, its change, the key."""
  topic = str(loc[0])
  if topic in ENTRY_KINDS:
    source = changes.sources.get((topic, int(loc[1])), topic)
    return f"{source}: {'.'.join(str(x) for x in loc[2:])}"
  where = str(folder / FILES[topic])
  if (topic, None) in changes.sources:
    where += f" with {changes.sources[(topic, None)]}"
  return f"{where}: {'.'.join(str(x) for x in loc[1:])}"


def check_changes(
  changes: Changes, master: Path, name: str
) -> list[tuple[int, str]]:
  """(id, problem) for changes to a master list: unknown ids or fields,
  nested fields, values of another type."""
  if not changes:
    return []
  id_field = ENTRY_KINDS[CHANGED_LISTS[name]][1]
  rows = {r[id_field]: r for r in load_json(master, name)}
  problems: list[tuple[int, str]] = []
  for row_id, fields in changes.items():
    row = rows.get(row_id)
    if row is None:
      problems.append((row_id, f"no such {id_field} in {name}"))
      continue
    for field, value in fields.items():
      if field not in row:
        problems.append((row_id, f"{field}: no such field"))
      elif field == id_field or isinstance(row[field], (list, dict)):
        problems.append((row_id, f"{field}: cannot be changed"))
      elif not same_type(row[field], value):
        game = type(row[field]).__name__
        problem = f"{field}: {type(value).__name__} where the game has {game}"
        problems.append((row_id, problem))
  return problems


def check_bonus_kmfs(
  bonus: dict[int, int], master: Path
) -> list[tuple[int, str]]:
  """(cardId, problem) for bonus KMFs: unknown pilots, unknown KMFs or KMFs
  without parts."""
  if not bonus:
    return []

  def ids(name: str, field: str) -> set[int]:
    return {r[field] for r in load_json(master, name)}

  cards = ids("cardList", "cardId")
  kmfs = ids("knightmareFrameList", "knightmareFrameId")
  with_parts = ids("knightmareFrameCustomizeList", "knightmareFrameId")
  problems: list[tuple[int, str]] = []
  for card_id, kmf_id in bonus.items():
    if card_id not in cards:
      problems.append((card_id, "no such cardId in cardList"))
    elif kmf_id not in kmfs:
      problems.append((card_id, f"no such knightmareFrameId {kmf_id}"))
    elif kmf_id not in with_parts:
      problems.append((card_id, f"KMF {kmf_id} has no parts"))
  return problems


def unchanged(
  changes: Changes, master: Path, name: str
) -> list[tuple[int, str]]:
  """(id, field) of changes that equal the game's value (after a patch,
  say): harmless, but worth a look."""
  if not changes:
    return []
  id_field = ENTRY_KINDS[CHANGED_LISTS[name]][1]
  rows = {r[id_field]: r for r in load_json(master, name)}
  return [
    (row_id, field)
    for row_id, fields in changes.items()
    for field, value in fields.items()
    if row_id in rows and rows[row_id].get(field) == value
  ]


def same_type(old: object, new: object) -> bool:
  if isinstance(old, bool) or isinstance(new, bool):
    return isinstance(old, bool) and isinstance(new, bool)
  if isinstance(old, float):
    return isinstance(new, (int, float))
  return type(old) is type(new)


def note_unchanged(rules: Rules) -> None:
  if STATE.master is None:
    return
  for name, kind in CHANGED_LISTS.items():
    for row_id, field in unchanged(getattr(rules, kind), STATE.master, name):
      logger.warning("{} {}: {} changes nothing", kind, row_id, field)


def configure(
  folder: Path, master: Path | None = None, database: Database | None = None
) -> None:
  """Read the rules; ValueError if they are broken."""
  with STATE.lock:
    rules = read(folder, database, master)
    STATE.folder, STATE.master, STATE.database = folder, master, database
    STATE.rules = rules
    STATE.stamp = stamp(folder, database)
    note_unchanged(rules)


def current() -> Rules:
  """The rules in force (the shipped defaults if none were configured)."""
  with STATE.lock:
    if STATE.rules is None:
      configure(STATE.folder, STATE.master, STATE.database)
    assert STATE.rules is not None
    return STATE.rules


def refresh() -> None:
  """Read the rules again if a file changed; on success tell the
  listeners, on an error keep the previous rules."""
  with STATE.lock:
    if STATE.rules is None:
      return
    now = stamp(STATE.folder, STATE.database)
    if now == STATE.stamp:
      return
    STATE.stamp = now
    try:
      STATE.rules = read(STATE.folder, STATE.database, STATE.master)
    except ValueError as e:
      logger.error("rules not changed, the edited files are broken:\n{}", e)
      return
    logger.info("rules read again")
    note_unchanged(STATE.rules)
    for listener in STATE.listeners:
      listener()


def on_change(listener: Callable[[], None]) -> None:
  STATE.listeners.append(listener)


def load_json(master: Path, name: str) -> list[Json]:
  return json.loads((Path(master) / f"{name}.json").read_text("utf-8"))


def master_list(master: Path, name: str) -> list[Json]:
  """A saved master list, with our changes (pilots, KMFs) applied."""
  rows = load_json(master, name)
  if name not in CHANGED_LISTS:
    return rows
  kind = CHANGED_LISTS[name]
  id_field = ENTRY_KINDS[kind][1]
  changes: Changes = getattr(current(), kind)
  for row in rows:
    row.update(changes.get(row[id_field], {}))
  return rows
