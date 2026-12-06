"""KMF actions (server/docs/54-kmf.md): carrying KMFs in and out of the
storage, dismantling, starting a development, colouring, the flags, and the
weapons (parts) of a KMF: select, unlock and revision.

Read from the captures of 2026-12-06 (carryIn, carryOut, dismantle,
development/start, color, customize select, unlock and revision: verified)
and the web app code (the flags). The costs come from the master lists:
knightmareFrameCustomizeList (revision steps, unlock cost), knightmareFrameList
(development tier, colouring request).

Revision (verified on 736 captured parts): a step adds its boosts to the
part; the boosts ending in _ALL (ATTACK_ALL, DEFENSE_ALL, COST_ALL, ...) add
to every part of the KMF. The revision class is revision // 3 + 1. The
part's `strength` is approximated, see approximate_strength.

Development skip and receive, the core conversion and the archive view
are read from the client code only (no capture).
"""

from datetime import datetime, timedelta
from pathlib import Path

from offline_server import cards, challenges, gacha, rules, seed, training
from offline_server.actions import Action, ActionError, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json, json_list

GOLD = "GOLD"
COMMON_KEY = "KMF_COMMON_KEY"
MISSING_KMF = "KMFが見つかりません。"
MISSING_PART = "武装が見つかりません。"
# The master lists by id.
FRAMES: dict[int, Json] = {}
PARTS: dict[int, Json] = {}


def configure(master: Path) -> None:
  """Load the KMFs and their parts; none if the lists are missing."""
  FRAMES.clear()
  PARTS.clear()
  if (master / "knightmareFrameList.json").is_file():
    FRAMES.update(
      {
        f["knightmareFrameId"]: f
        for f in rules.master_list(master, "knightmareFrameList")
      }
    )
  if (master / "knightmareFrameCustomizeList.json").is_file():
    PARTS.update(
      {
        p["knightmareFrameCustomizeId"]: p
        for p in rules.master_list(master, "knightmareFrameCustomizeList")
      }
    )


def kmf_row(act: Action, user_kmf_id: object) -> Json:
  row = (
    act.find("userKnightmareFrameList", user_kmf_id)
    if isinstance(user_kmf_id, str)
    else None
  )
  if row is None:
    raise ActionError("エラー", MISSING_KMF)
  return row


def kmf_rows(act: Action, body: Body) -> list[Json]:
  """The account's KMF rows of a request's userKnightmareFrameIdList."""
  ids: list[object] = json_list(as_json(body), "userKnightmareFrameIdList")
  if not ids or len(set(map(str, ids))) != len(ids):
    raise ActionError("エラー", MISSING_KMF)
  return [kmf_row(act, i) for i in ids]


def costs(
  step: Json, gold_key: str, item_key: str, quantity_key: str
) -> dict[str, int]:
  """The gold and the items (up to five) a master step takes."""
  out: dict[str, int] = {GOLD: step.get(gold_key) or 0}
  for i in range(1, 6):
    if step.get(f"{item_key}{i}"):
      out[step[f"{item_key}{i}"]] = step[f"{quantity_key}{i}"]
  return out


# The storage and the flags -------------------------------------------------


def carry(act: Action, body: Body, in_storage: bool) -> None:
  for row in kmf_rows(act, body):
    act.put("userKnightmareFrameList", {**row, "isInStorage": in_storage})


@action("knightmareFrame/carryIn")
def carry_in(act: Action, body: Body) -> None:
  """Put KMFs into the storage {userKnightmareFrameIdList}."""
  carry(act, body, True)


@action("knightmareFrame/carryOut")
def carry_out(act: Action, body: Body) -> None:
  """Take KMFs out of the storage."""
  carry(act, body, False)


def flag(act: Action, body: Body, field: str, value: bool) -> None:
  row = kmf_row(act, as_json(body).get("userKnightmareFrameId"))
  act.put("userKnightmareFrameList", {**row, field: value})


@action("knightmareFrame/addFavorite")
def add_favorite(act: Action, body: Body) -> None:
  """{userKnightmareFrameId}; read from the client, not captured."""
  flag(act, body, "favorite", True)


@action("knightmareFrame/removeFavorite")
def remove_favorite(act: Action, body: Body) -> None:
  flag(act, body, "favorite", False)


@action("knightmareFrame/protect")
def protect(act: Action, body: Body) -> None:
  """Lock a KMF against dismantling (`protection`)."""
  flag(act, body, "protection", True)


@action("knightmareFrame/unProtect")
def un_protect(act: Action, body: Body) -> None:
  flag(act, body, "protection", False)


# Dismantling ---------------------------------------------------------------


@action("knightmareFrame/dismantle")
def dismantle(act: Action, body: Body) -> None:
  """Dismantle KMFs {userKnightmareFrameIdList}: each gives one core luminous
  (userKnightmareFrameKeyList) of its kind and takes the KMF and its parts
  (verified). A protected KMF is refused (a guess). The answer lists the
  deleted rows whole: the client reads their ids."""
  rows = kmf_rows(act, body)
  if any(r.get("protection") for r in rows):
    raise ActionError("エラー", "ロックされているKMFは解体できません。")
  gone = {r["userKnightmareFrameId"] for r in rows}
  parts = [
    p
    for p in act.list("userKnightmareFrameCustomizeList")
    if p["userKnightmareFrameId"] in gone
  ]
  for row in rows:
    key = act.find("userKnightmareFrameKeyList", row["knightmareFrameId"]) or {
      "knightmareFrameId": row["knightmareFrameId"],
      "quantity": 0,
      "createdAt": now(),
    }
    act.put(
      "userKnightmareFrameKeyList", {**key, "quantity": key["quantity"] + 1}
    )
    act.delete("userKnightmareFrameList", row["userKnightmareFrameId"])
  for part in parts:
    act.delete(
      "userKnightmareFrameCustomizeList", part["userKnightmareFrameCustomizeId"]
    )
  act.extra["deleted"] = {
    "userKnightmareFrameList": rows,
    "userKnightmareFrameCustomizeList": parts,
  }
  challenges.update(act, {})


# Development ---------------------------------------------------------------


@action("knightmareFrame/development/start")
def development_start(act: Action, body: Body) -> None:
  """Start developing a KMF {frameNo, knightmareFrameId}: a line (frameNo)
  takes one core luminous of the KMF and the gold of its tier, and is done
  after the tier's minutes (verified)."""
  request = as_json(body)
  line, frame_id = request.get("frameNo"), request.get("knightmareFrameId")
  if not isinstance(line, int) or not isinstance(frame_id, int) or line < 1:
    raise ActionError("エラー", "開発できません。")
  frame = FRAMES.get(frame_id)
  if frame is None:
    raise ActionError("エラー", "開発できません。")
  at = now()
  busy = act.find("userKnightmareFrameDevelopmentList", line)
  if busy and not busy.get("receivedAt"):
    raise ActionError("エラー", "このラインは開発中です。")
  key = act.find("userKnightmareFrameKeyList", frame_id)
  if key is None or key["quantity"] < 1:
    raise ActionError("エラー", "コアルミナスが足りません。")
  tier = frame["knightmareFrameTier"]
  cards.pay(act, {GOLD: tier["needGold"]})
  act.put(
    "userKnightmareFrameKeyList", {**key, "quantity": key["quantity"] - 1}
  )
  act.put(
    "userKnightmareFrameDevelopmentList",
    {
      "frameNo": line,
      "knightmareFrameId": frame_id,
      "startAt": at,
      "endAt": (
        datetime.fromisoformat(at) + timedelta(minutes=tier["needMinutes"])
      ).isoformat(),
      "createdAt": (busy or {}).get("createdAt") or at,
    },
  )


def finished_line(act: Action, body: Body) -> Json:
  """The development line {frameNo} that holds a KMF not received yet."""
  line_no = as_json(body).get("frameNo")
  line = (
    act.find("userKnightmareFrameDevelopmentList", line_no)
    if isinstance(line_no, int)
    else None
  )
  if line is None or line.get("receivedAt"):
    raise ActionError("エラー", "開発中のKMFがありません。")
  return line


@action("knightmareFrame/development/skip")
def development_skip(act: Action, body: Body) -> None:
  """Finish a development at once {frameNo}: 5 sakuradite for each 15
  whole minutes left (rounded up), at least 5 (the client's price; not
  captured). The client
  calls development/receive next."""
  line = finished_line(act, body)
  at = now()
  left = (
    datetime.fromisoformat(line["endAt"]) - datetime.fromisoformat(at)
  ).total_seconds()
  if left > 0:
    minutes = int(left // 60)
    stones = max(5, 5 * -(-minutes // 15))
    gacha.pay(
      act,
      {"needQuantity": stones, "needPointKind": "MONEY"},
      "サクラダイトが足りません。",
    )
    act.put("userKnightmareFrameDevelopmentList", {**line, "endAt": at})


@action("knightmareFrame/development/receive")
def development_receive(act: Action, body: Body) -> None:
  """Collect a finished development {frameNo}: the KMF is added (another one
  of a kind already owned too) with all its parts, the first by sortKey
  selected, and the line is marked `receivedAt` (the client treats such a
  line as free). Read from the client, not captured."""
  line = finished_line(act, body)
  at = now()
  if line["endAt"] > at:
    raise ActionError("エラー", "開発が完了していません。")
  frame_id = line["knightmareFrameId"]
  row = seed.user_kmf({"knightmareFrameId": frame_id}, at)
  row["isNew"] = True
  act.put("userKnightmareFrameList", row)
  own = sorted(
    (p for p in PARTS.values() if p["knightmareFrameId"] == frame_id),
    key=lambda p: p.get("sortKey", 0),
  )
  for i, part in enumerate(own):
    act.put(
      "userKnightmareFrameCustomizeList",
      seed.user_customize(part, row["userKnightmareFrameId"], at, i == 0),
    )
  gacha.note_collection(act, frame_id, at)
  act.put("userKnightmareFrameDevelopmentList", {**line, "receivedAt": at})
  challenges.update(act, {"KMF_DEVELOPMENT_COUNT": 1})


# Cores and the collection --------------------------------------------------


@action("knightmareFrameKey/disassemble")
def key_disassemble(act: Action, body: Body) -> None:
  """Convert core luminous of single KMFs {disassembleList: [{knightmareFrameId,
  num}]} into common core luminous, one for one (the client's rate; not
  captured)."""
  entries = [as_json(e) for e in json_list(as_json(body), "disassembleList")]
  wanted = [(e.get("knightmareFrameId"), e.get("num")) for e in entries]
  choice = "変換するアイテムを選択してください。"
  if not wanted or len({k for k, _ in wanted}) < len(wanted):
    raise ActionError("エラー", choice)
  total = 0
  for frame_id, num in wanted:
    if not (isinstance(frame_id, int) and isinstance(num, int) and num > 0):
      raise ActionError("エラー", choice)
    key = act.find("userKnightmareFrameKeyList", frame_id)
    if key is None or key["quantity"] < num:
      raise ActionError("エラー", "変換するアイテムが足りません。")
    act.put(
      "userKnightmareFrameKeyList", {**key, "quantity": key["quantity"] - num}
    )
    total += num
  training.change_item(act, COMMON_KEY, total)


@action("knightmareFrameCollection/archive/view")
def archive_view(act: Action, body: Body) -> None:
  """Mark a KMF's archive entry seen {knightmareFrameId} (`isArchiveNew`
  off); read from the client."""
  frame_id = as_json(body).get("knightmareFrameId")
  entry = (
    act.find("userKnightmareFrameCollectionList", frame_id)
    if isinstance(frame_id, int)
    else None
  )
  if entry is None:
    raise ActionError("エラー", MISSING_KMF)
  act.put("userKnightmareFrameCollectionList", {**entry, "isArchiveNew": False})


# Colouring -----------------------------------------------------------------


@action("knightmareFrame/color")
def color(act: Action, body: Body) -> None:
  """Paint a KMF {userKnightmareFrameId, customColorR, customColorG,
  customColorB}: the KMF's colouring request takes its items (verified: the
  bottle and the spray gun) and the custom colour is used from then on."""
  request = as_json(body)
  row = kmf_row(act, request.get("userKnightmareFrameId"))
  frame = FRAMES.get(row["knightmareFrameId"], {})
  channels = {f"customColor{c}": request.get(f"customColor{c}") for c in "RGB"}
  if frame.get("disabledColoring") or not all(
    isinstance(v, int) and 0 <= v <= 255 for v in channels.values()
  ):
    raise ActionError("エラー", "カラーリングできません。")
  cards.pay(
    act, frame.get("knightmareFrameColoringRequest", {}).get("needItemMap", {})
  )
  act.put(
    "userKnightmareFrameList", {**row, **channels, "useCustomColor": True}
  )


@action("knightmareFrame/useColor")
def use_color(act: Action, body: Body) -> None:
  """Show the custom colour again (read from the client, not captured)."""
  row = kmf_row(act, as_json(body).get("userKnightmareFrameId"))
  if "customColorR" not in row:
    raise ActionError("エラー", "カラーリングされていません。")
  flag(act, body, "useCustomColor", True)


@action("knightmareFrame/notUseColor")
def not_use_color(act: Action, body: Body) -> None:
  flag(act, body, "useCustomColor", False)


# The parts of a KMF --------------------------------------------------------


def part_row(act: Action, body: Body) -> tuple[Json, Json]:
  """The account's part row of {userKnightmareFrameCustomizeId} and its
  master part."""
  part_id = as_json(body).get("userKnightmareFrameCustomizeId")
  row = (
    act.find("userKnightmareFrameCustomizeList", part_id)
    if isinstance(part_id, str)
    else None
  )
  part = PARTS.get(row["knightmareFrameCustomizeId"]) if row else None
  if row is None or part is None:
    raise ActionError("エラー", MISSING_PART)
  return row, part


def siblings(act: Action, row: Json) -> list[Json]:
  """The other parts of the part's KMF."""
  return [
    p
    for p in act.list("userKnightmareFrameCustomizeList")
    if p["userKnightmareFrameId"] == row["userKnightmareFrameId"]
    and p["userKnightmareFrameCustomizeId"]
    != row["userKnightmareFrameCustomizeId"]
  ]


@action("knightmareFrameCustomize/select")
def select(act: Action, body: Body) -> None:
  """Make a part the KMF's selected one {userKnightmareFrameCustomizeId}."""
  row, _ = part_row(act, body)
  if row.get("locked"):
    raise ActionError("エラー", "武装が解放されていません。")
  for other in siblings(act, row):
    if other.get("selected"):
      act.put("userKnightmareFrameCustomizeList", {**other, "selected": False})
  act.put("userKnightmareFrameCustomizeList", {**row, "selected": True})


@action("knightmareFrameCustomize/unlock")
def unlock(act: Action, body: Body) -> None:
  """Unlock a part {userKnightmareFrameCustomizeId} for the gold and items of
  its knightmareFrameCustomizeUnlock (verified: 48,000 gold and four items)."""
  row, part = part_row(act, body)
  step = part.get("knightmareFrameCustomizeUnlock")
  if not row.get("locked") or step is None:
    raise ActionError("エラー", "この武装は解放できません。")
  cards.pay(act, costs(step, "needGold", "needItemId", "needQuantity"))
  act.put("userKnightmareFrameCustomizeList", {**row, "locked": False})
  challenges.update(act, {"KMF_CUSTOMIZE_OPEN_COUNT": 1})


def approximate_strength(part: Json, attack: int, defense: int) -> int:
  """The part's strength between its master values at the start and the most
  (attack and defense taken together). The real formula is unknown; against
  757 captured parts this is exact for 63 percent (85 percent within 5, 97
  percent within 10; mean error 0.5 at revision 0, 7.0 above), the worst
  176 off."""
  if "strength" not in part or "maxStrength" not in part:
    return part.get("strength", 0)
  span = (part["maxAttack"] - part["attack"]) + (
    part["maxDefense"] - part["defense"]
  )
  grown = (attack - part["attack"]) + (defense - part["defense"])
  share = grown / span if span else 0
  return round(
    part["strength"] + share * (part["maxStrength"] - part["strength"])
  )


def boosted(row: Json, boosts: dict[str, int]) -> Json:
  """The part with its stats raised by boosts {CODE: value}."""
  grown = {
    **row,
    "attack": row["attack"] + boosts.get("ATTACK", 0),
    "defense": row["defense"] + boosts.get("DEFENSE", 0),
    "cost": row["cost"] + boosts.get("COST", 0),
    "blockNum": row["blockNum"] + boosts.get("BLOCK_NUM", 0),
  }
  part = PARTS[row["knightmareFrameCustomizeId"]]
  grown["strength"] = approximate_strength(
    part, grown["attack"], grown["defense"]
  )
  return grown


def step_boosts(step: Json) -> tuple[dict[str, int], dict[str, int]]:
  """A revision step's boosts: for the part, and for all parts (_ALL)."""
  own: dict[str, int] = {}
  every: dict[str, int] = {}
  for i in range(1, 5):
    code = step.get(f"boostCode{i}")
    if not code:
      continue
    value = int(step[f"boostValue{i}"])
    target, name = (every, code[:-4]) if code.endswith("_ALL") else (own, code)
    target[name] = target.get(name, 0) + value
  return own, every


@action("knightmareFrameCustomize/enforce/revision")
def enforce_revision(act: Action, body: Body) -> None:
  """The next revision of a part {userKnightmareFrameCustomizeId}: its step's
  gold and items are taken, the boosts raise the part (and all parts for the
  _ALL ones), the skill level may rise, and revisionClass is revision // 3 +
  1 (verified on captured parts)."""
  row, part = part_row(act, body)
  step = part.get("revisionGroup", {}).get(f"revision{row['revision'] + 1}")
  if row.get("locked") or step is None:
    raise ActionError("エラー", "これ以上改造できません。")
  cards.pay(act, costs(step, "needGold", "needItemId", "needQuantity"))
  own, every = step_boosts(step)
  for other in siblings(act, row):
    act.put("userKnightmareFrameCustomizeList", boosted(other, every))
  revision = row["revision"] + 1
  grown = boosted(
    row, {k: own.get(k, 0) + every.get(k, 0) for k in {*own, *every}}
  )
  grown.update(
    revision=revision,
    revisionClass=revision // 3 + 1,
    knightmareFrameSkillLevel=row["knightmareFrameSkillLevel"]
    + own.get("KMF_SKILL_LEVEL_UP", 0),
  )
  act.put("userKnightmareFrameCustomizeList", grown)
  challenges.update(act, {"KMF_CUSTOMIZE_REVISION_COUNT": 1})
