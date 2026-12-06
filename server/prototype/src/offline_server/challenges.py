"""Missions (server/docs/51-missions.md): the permanent goals with rewards, listed
on the mission screen in seven lists (daily, weekly, total, beginner,
limited, side and entangle).

Definitions come from `challenges.json` in the folder [content] quests, made
by `offline-server prepare challenges` from the missions the real server
embedded in its answers. A row is stored as {challengeId, clearedCount,
clearedAt, receivedAt} and answered with its definition (actions.VIEWS).

What a mission counts is its `bean` (verified on the captures of 2026-12-06):
  counters add up what the player does: CARD_REVISION_TIMES_COUNT and
    CARD_LIMIT_BREAK_TIMES_COUNT count one per revision or limit break
  state beans measure the account: pilots at a level, revision or trust
    rank, pilots owned, the player rank, the rank of one pilot type
  CLEAR_TOTAL_CHALLENGE_COUNT counts the total missions cleared
A mission is cleared when `clearedCount` reaches its `count`; clearing it
opens the missions that name it in `requiredChallengeId`, at the same count
for a counter. Rewards are paid by challenge/.../receive.

Built so far: the lists the pilot and KMF beans live in (COUNTED), opened and
counted when a pilot or KMF action or a page reads them. The KMF beans: part
unlocks and revisions are counters, the KMFs owned and the KMFs with a part at
a revision class (state beans; what the stage bean measures is a guess, no
capture shows it). Missions of other beans (quests, chapters, guild, arena)
are opened and stay at 0.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from offline_server import actions, gacha
from offline_server.actions import Action, ActionError, Handler, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json

TOTAL = "userTotalChallengeList"
# The lists whose missions are opened and counted.
COUNTED = (TOTAL, "userBeginnerChallengeList")
# challenge/<path>/receive and challenge/<path>/receive/all, by list.
PATHS = {
  "daily": "userDailyChallengeList",
  "weekly": "userWeeklyChallengeList",
  "total": TOTAL,
  "beginner": "userBeginnerChallengeList",
  "limited": "userLimitedChallengeList",
  "side/total": "userSideTotalChallengeList",
  "entangle/total": "userEntangleTotalChallengeList",
}
PILOT_TYPES = {"KING", "QUEEN", "ROOK", "BISHOP", "KNIGHT", "STAR"}
META_BEAN = "CLEAR_TOTAL_CHALLENGE_COUNT"
LONG_MAX = 2**63 - 1
PRESENT_DAYS = 90

# The definitions by list and challengeId.
DEFINITIONS: dict[str, dict[int, Json]] = {}


def configure(folder: Path | None) -> None:
  """Load the definitions; none if challenges.json is missing."""
  DEFINITIONS.clear()
  if folder is not None and (Path(folder) / "challenges.json").is_file():
    raw: Json = json.loads(
      (Path(folder) / "challenges.json").read_text(encoding="utf-8")
    )
    DEFINITIONS.update(
      {m: {int(i): c for i, c in by_id.items()} for m, by_id in raw.items()}
    )


def enabled() -> bool:
  return bool(DEFINITIONS)


def definition(model: str, challenge_id: int) -> Json | None:
  return DEFINITIONS.get(model, {}).get(challenge_id)


def make_view(model: str) -> Callable[[Json], Json | None]:
  def view(row: Json) -> Json | None:
    mission = definition(model, row["challengeId"])
    return None if mission is None else {**row, "challenge": mission}

  return view


for list_model in PATHS.values():
  actions.VIEWS[list_model] = make_view(list_model)


# Counting ------------------------------------------------------------------


@dataclass
class Snapshot:
  """What the state beans measure, read once per update."""

  levels: list[int]
  revisions: list[int]
  bonds: list[int]
  owned: int
  ranks: dict[str, int]
  player_rank: int
  kmfs_owned: int
  kmf_stages: list[int]


def snapshot(act: Action) -> Snapshot:
  pilots = act.list("userCardList")
  stages: dict[str, int] = {}
  for part in act.list("userKnightmareFrameCustomizeList"):
    kmf = part["userKnightmareFrameId"]
    stages[kmf] = max(stages.get(kmf, 0), part.get("revisionClass", 0))
  return Snapshot(
    levels=[p["level"] for p in pilots],
    revisions=[p["revision"] for p in pilots],
    bonds=[p["bondsLevel"] for p in pilots],
    owned=len({p["cardId"] for p in pilots}),
    ranks={
      r["attribute"]: r["level"] for r in act.list("userCardAttributeRankList")
    },
    player_rank=(act.get("gameUser") or {}).get("rank", 1),
    kmfs_owned=len(
      {k["knightmareFrameId"] for k in act.list("userKnightmareFrameList")}
    ),
    kmf_stages=list(stages.values()),
  )


def measure(state: Snapshot, bean: str, parameter: str | None) -> int | None:
  """What a state bean measures now; None for a counter."""
  need = int(parameter) if parameter and parameter.isdigit() else 0
  match bean:
    case "CARD_LEVEL_UP_COUNT":
      return sum(level >= need for level in state.levels)
    case "CARD_REVISION_COUNT":
      return sum(revision >= need for revision in state.revisions)
    case "BONDS_LEVEL_UP_COUNT":
      return sum(bonds >= need for bonds in state.bonds)
    case "COLLECT_CARD":
      return state.owned
    case "USER_RANK":
      return state.player_rank
    case "COLLECT_KNIGHTMARE_FRAME":
      return state.kmfs_owned
    case "KMF_CUSTOMIZE_REVISION_STAGE_COUNT":
      return sum(stage >= need for stage in state.kmf_stages)
    case _:
      pass
  pilot_type = bean.removeprefix("PILOT_TYPE_RANK_").removesuffix("_COUNT")
  if pilot_type in PILOT_TYPES:
    return state.ranks.get(pilot_type, 1)
  return None


def cleared(mission: Json, row: Json) -> bool:
  return row["clearedCount"] >= mission["count"]


def opens(mission: Json, rows: dict[int, Json], model: str) -> bool:
  """A mission opens when the one it names is cleared (or unknown)."""
  required = mission.get("requiredChallengeId")
  if required is None:
    return True
  before = definition(model, required)
  return before is None or (
    required in rows and cleared(before, rows[required])
  )


def count_row(
  mission: Json,
  row: Json,
  state: Snapshot,
  events: Mapping[str, int],
  rows: dict[int, Json],
  model: str,
) -> int:
  """The mission's new clearedCount: never less, never above its count."""
  bean = mission["bean"]
  measured = measure(state, bean, mission.get("parameter"))
  if bean == META_BEAN:
    measured = sum(
      cleared(m, rows[i]) for i, m in DEFINITIONS[model].items() if i in rows
    )
  if measured is None:
    measured = row["clearedCount"] + events.get(bean, 0)
  return min(max(measured, row["clearedCount"]), mission["count"])


def note(title: str, content: str) -> Json:
  return {
    "title": title,
    "content": content,
    "category": "PURPLE",
    "slow": False,
    "priority": False,
  }


def update_list(
  act: Action,
  model: str,
  state: Snapshot,
  events: Mapping[str, int],
  at: str,
) -> list[Json]:
  """Open and count the missions of one list; returns the notifications."""
  rows = {r["challengeId"]: r for r in act.list(model)}
  stored = {i: dict(r) for i, r in rows.items()}
  notes: list[Json] = []
  counted_events: Mapping[str, int] = events
  progress = True
  while progress:
    progress = False
    for challenge_id, mission in DEFINITIONS[model].items():
      row = rows.get(challenge_id)
      opened = row is None and "requiredChallengeId" in mission
      if row is None:
        if not opens(mission, rows, model):
          continue
        required = mission.get("requiredChallengeId", 0)
        before = rows.get(required, {})
        row = rows[challenge_id] = {
          "challengeId": challenge_id,
          "clearedCount": before.get("clearedCount", 0),
        }
        # Only what this update opened is news; a fresh account's first
        # update would otherwise announce every chain.
        if required in stored:
          notes.append(note("トータルミッション解放", mission["displayName"]))
        progress = True
      was_cleared = cleared(mission, row)
      # A mission opened by the clear of its predecessor starts at that
      # count: the same event is not counted twice.
      raised = {} if opened else counted_events
      total = count_row(mission, row, state, raised, rows, model)
      if total != row["clearedCount"]:
        row["clearedCount"] = total
        progress = True
      if cleared(mission, row) and not was_cleared:
        row["clearedAt"] = at
        progress = True
        if challenge_id in stored:
          notes.append(note("トータルミッション達成", mission["displayName"]))
    counted_events = {}
  for challenge_id, row in rows.items():
    if row != stored.get(challenge_id):
      act.put(model, row)
  return notes if model == TOTAL else []


def update(act: Action, events: Mapping[str, int]) -> None:
  """Open the missions that are due and count what an action did: `events`
  are the counter beans it raised (bean to times). The changed rows go in
  the action's answer, the achievements in its floatingNotificationList."""
  if not enabled():
    return
  state, at = snapshot(act), now()
  notes = [
    n
    for model in COUNTED
    if model in DEFINITIONS
    for n in update_list(act, model, state, events, at)
  ]
  if notes:
    act.extra["floatingNotificationList"] = [
      *act.extra.get("floatingNotificationList", []),
      *notes,
    ]


def refresh(act: Action) -> None:
  """Open and count the missions a page is about to show."""
  update(act, {})


def page_fields(name: str) -> Json:
  """MissionTop's own field: the end of the week (Sunday 23:59:59, verified
  on the capture of Sunday 2026-12-06)."""
  if name != "MissionTop":
    return {}
  today = datetime.now(JAPAN).date()
  sunday = today + timedelta(days=6 - today.weekday())
  close = datetime(
    sunday.year, sunday.month, sunday.day, 23, 59, 59, tzinfo=JAPAN
  )
  return {"weeklyChallengeCloseAt": close.isoformat()}


# Receiving -----------------------------------------------------------------


def reward_code(mission: Json) -> str:
  return (
    f"{mission['presentType']}_{mission['genericCode']}_{mission['itemNum']}"
  )


def present_record(act: Action, mission: Json, at: str) -> Json:
  """The `results` entry the client shows in its reward popup (the fields of
  the captured answer; ids derive from the time the way the capture's do)."""
  moment = datetime.fromisoformat(at)
  seconds = int(moment.timestamp())
  nanos = moment.microsecond * 1000
  kind = mission["presentType"]
  target = {"ITEM": "itemId", "CARD": "cardId"}.get(kind, "genericId")
  expires = (moment + timedelta(days=PRESENT_DAYS)).replace(
    hour=23, minute=59, second=59, microsecond=0
  )
  return {
    "toUserId": (act.get("user") or {}).get("id", ""),
    "instanceId": f"{seconds}{nanos:09d}" + "0" * 8,
    "presentType": kind,
    "quantity": mission["itemNum"],
    target: mission["genericCode"],
    "presentDate": at,
    "reversePresentDate": LONG_MAX - seconds,
    "expiredAt": expires.isoformat(),
    "presentComment": mission["rewardComment"],
    "originType": "CHALLENGE",
    "createdAt": at,
    "ttl": seconds + PRESENT_DAYS * 86400,
  }


def receive(act: Action, models: list[str], only: int | None) -> None:
  """Pay the missions that are cleared and not yet received (all of them, or
  the one named); the answer lists what was paid in `results`."""
  at = now()
  paid: list[Json] = []
  for model in models:
    for row in act.list(model):
      mission = definition(model, row["challengeId"])
      if mission is None or row.get("receivedAt"):
        continue
      if only not in (None, row["challengeId"]) or not cleared(mission, row):
        continue
      gacha.give_reward(act, reward_code(mission), 1, at)
      act.put(model, {**row, "receivedAt": at})
      paid.append(present_record(act, mission, at))
  if only is not None and not paid:
    raise ActionError("エラー", "受け取れる報酬がありません。")
  update(act, {})
  act.extra["results"] = paid


def receive_one(model: str) -> Handler:
  def handler(act: Action, body: Body) -> None:
    challenge_id = as_json(body).get("challengeId")
    if not isinstance(challenge_id, int):
      raise ActionError("エラー", "受け取れる報酬がありません。")
    receive(act, [model], challenge_id)

  return handler


def receive_all(models: list[str]) -> Handler:
  def handler(act: Action, body: Body) -> None:
    receive(act, models, None)

  return handler


for list_path, list_model in PATHS.items():
  action(f"challenge/{list_path}/receive")(receive_one(list_model))
  action(f"challenge/{list_path}/receive/all")(receive_all([list_model]))
# The all-in-one button leaves the event missions to their own button.
action("challenge/receive/all")(
  receive_all([m for p, m in PATHS.items() if p != "limited"])
)
