"""Expeditions (server/docs/53-expeditions.md): areas of ten or so stages the
player fights one after the other with a deck of their own (EXPEDITION to
EXPEDITION5), the pilots' HP carrying over from stage to stage.

Definitions: the stages are the quests of type EXPEDITION (quests.json), the
areas come from `expedition_areas.json` in the folder [content] quests, made
by `offline-server prepare expeditions` from the areas the real server
embedded in its answers, and the stage rewards are the master list
expeditionStageRewardList. A row of userExpeditionAreaList is stored as
{areaId, expeditionAreaStatus, createdAt, startedAt?, clearedAt?} and
answered with its `area` (actions.VIEWS).

Built from the capture of 2026-12-06 (area 188): area/start, area/skip and
the stage battles. area/return and area/skipAll were never captured; they
follow the client code and the user's description (see the doc).

Only areas without an event are offered (the permanent ones, 183 to 188 as
far as captured): the event areas need their own sortie counts and open
conditions.
"""

import json
from datetime import datetime
from pathlib import Path

from offline_server import actions, gacha, quests, rules
from offline_server.actions import Action, ActionError, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

AREAS_MODEL = "userExpeditionAreaList"
DECK_TYPES = (
  "EXPEDITION",
  "EXPEDITION2",
  "EXPEDITION3",
  "EXPEDITION4",
  "EXPEDITION5",
)
OPENED = "OPENED"
SORTIE = "SORTIE"
RETURN = "RETURN"
CLEAR = "CLEAR"
NOT_PLAYED = "NOT_PLAYED"

# The area definitions by areaId, and the master rewards by questId.
AREAS: dict[int, Json] = {}
REWARDS: dict[int, list[Json]] = {}


def configure(folder: Path | None, master: Path) -> None:
  """Load the areas and the stage rewards; no areas if the file is missing."""
  AREAS.clear()
  REWARDS.clear()
  if folder is not None and (Path(folder) / "expedition_areas.json").is_file():
    raw: Json = json.loads(
      (Path(folder) / "expedition_areas.json").read_text(encoding="utf-8")
    )
    AREAS.update({int(i): area for i, area in raw.items()})
  if (master / "expeditionStageRewardList.json").is_file():
    for reward in rules.master_list(master, "expeditionStageRewardList"):
      REWARDS.setdefault(reward["questId"], []).append(reward)


def enabled() -> bool:
  return bool(AREAS)


def make_view(row: Json) -> Json | None:
  """The stored row with its area, as the client gets it (left out for an
  area we have no definition of)."""
  area = AREAS.get(row["areaId"])
  if area is None:
    return None
  return {"areaId": row["areaId"], "area": area, **row}


actions.VIEWS[AREAS_MODEL] = make_view


# Areas and stages ----------------------------------------------------------


def is_open(area: Json, at: datetime) -> bool:
  """Whether the area's schedule has started and not closed."""
  schedule = json_obj(area, "schedule")
  start: str | None = schedule.get("startDate")
  close: str | None = schedule.get("closeDate")
  return bool(
    start
    and close
    and datetime.fromisoformat(start) <= at < datetime.fromisoformat(close)
  )


def stages(area_id: int) -> list[Json]:
  """The area's stage quests, first stage first."""
  return sorted(
    (
      q
      for q in quests.data().quests.values()
      if q["questType"] == "EXPEDITION" and q.get("areaId") == area_id
    ),
    key=lambda q: q["questId"],
  )


def stage_row(quest_id: int, created: str) -> Json:
  return {
    "questId": quest_id,
    "questStatus": NOT_PLAYED,
    "bestQuestRank": "NONE",
    "clearedMission1": False,
    "clearedMission2": False,
    "clearedMission3": False,
    "createdAt": created,
  }


def refresh(act: Action) -> None:
  """Make the rows of the areas that are open now: the area as OPENED and
  its stages as NOT_PLAYED (the first one opens with the sortie)."""
  if not enabled() or not quests.enabled():
    return
  at = datetime.now(JAPAN)
  created = now()
  have = {r["areaId"] for r in act.list(AREAS_MODEL)}
  have_stages = {r["questId"] for r in act.list("userQuestList")}
  for area_id, area in AREAS.items():
    if area.get("eventId") or not is_open(area, at):
      continue
    if area_id not in have:
      act.put(
        AREAS_MODEL,
        {
          "areaId": area_id,
          "expeditionAreaStatus": OPENED,
          "createdAt": created,
        },
      )
    for stage in stages(area_id):
      if stage["questId"] not in have_stages:
        act.put("userQuestList", stage_row(stage["questId"], created))


def area_row(act: Action, body: Body) -> Json:
  """The account's row of the area the request names."""
  area_id = as_json(body).get("areaId")
  row = act.find(AREAS_MODEL, area_id) if isinstance(area_id, int) else None
  if row is None or row["areaId"] not in AREAS:
    raise ActionError("遠征エリア", "このエリアには出撃できません。")
  return row


def stage_rows(act: Action, area_id: int) -> list[Json]:
  """The account's rows of the area's stages, first stage first."""
  rows = {r["questId"]: r for r in act.list("userQuestList")}
  return [rows[s["questId"]] for s in stages(area_id) if s["questId"] in rows]


# The daily sortie count ----------------------------------------------------


def spend_sortie(act: Action) -> None:
  """One sortie of the day: gameUser.sortieCount counts from the day
  sortieStartedAt names (JST) and the limit is maxSortieCount."""
  user = act.get("gameUser") or {}
  started = user.get("sortieStartedAt")
  today = datetime.now(JAPAN).date()
  same_day = bool(started) and (
    datetime.fromisoformat(started).astimezone(JAPAN).date() == today
  )
  count = user.get("sortieCount", 0) if same_day else 0
  if count >= user.get("maxSortieCount", 1):
    raise ActionError("遠征エリア", "残り出撃回数が0のため出撃できません。")
  act.update("gameUser", sortieCount=count + 1, sortieStartedAt=now())


# Leaving an area -----------------------------------------------------------


def drop_decks(act: Action) -> list[Json]:
  """Delete the expedition decks (the client removes them from `deleted`
  and forms them again from the main decks); returns them."""
  decks = [d for d in act.list("userDeckList") if d["deckType"] in DECK_TYPES]
  for deck in decks:
    act.delete("userDeckList", deck["deckType"])
  # The client reads `deckType` of each deleted entry, so the answer lists
  # the whole rows, not the keys (verified on the captured skip).
  act.extra["deleted"] = {"userDeckList": decks}
  return decks


def forget_hp(act: Action, decks: list[Json]) -> None:
  """End the HP carry-over of the pilots and KMFs: the ones that carry it and
  the ones of the given decks are answered clean."""
  card_ids = {
    d[f"userCardId{i}"]
    for d in decks
    for i in range(1, 11)
    if d.get(f"userCardId{i}")
  }
  kmf_ids = {
    d[f"userKnightmareFrameId{i}"]
    for d in decks
    for i in range(1, 11)
    if d.get(f"userKnightmareFrameId{i}")
  }
  for card in act.list("userCardList"):
    if card["userCardId"] in card_ids or "expeditionHp" in card:
      for field in (
        "expeditionHp",
        "expeditionHpOfDefault",
        "expeditionHpOfPassiveRise",
      ):
        card.pop(field, None)
      card["expeditionDeadFlg"] = False
      act.put("userCardList", card)
  for kmf in act.list("userKnightmareFrameList"):
    if kmf["userKnightmareFrameId"] in kmf_ids:
      kmf["skillPoint"] = 0
      kmf["expeditionDeadFlg"] = False
      act.put("userKnightmareFrameList", kmf)


def reset_run(act: Action, area_id: int) -> None:
  """Throw the run away: the stages back to NOT_PLAYED (their dates kept, as
  the skip answer shows), the HP carry-over ended and the expedition decks
  removed."""
  for stage in stage_rows(act, area_id):
    stage["questStatus"] = NOT_PLAYED
    act.put("userQuestList", stage)
  forget_hp(act, drop_decks(act))


def finish_area(act: Action, row: Json) -> None:
  """The area is cleared: its status and date, and the run is over."""
  row["expeditionAreaStatus"] = CLEAR
  row["clearedAt"] = now()
  act.put(AREAS_MODEL, row)
  reset_run(act, row["areaId"])


def remember_hp(act: Action, status: Json) -> None:
  """Keep the pilots' HP and the KMF skill points a won stage reports
  (battleResult.expeditionData); the next stage starts from them."""
  for pilot in json_list(status, "pilotStatusData"):
    row = act.find("userCardList", pilot.get("userPilotId", ""))
    if row is None or pilot.get("hp") is None:
      continue
    row["expeditionHp"] = pilot["hp"]
    row["expeditionHpOfDefault"] = pilot.get("hpOfDefault")
    row["expeditionHpOfPassiveRise"] = pilot.get("hpOfPassiveRise")
    row["expeditionDeadFlg"] = pilot["hp"] <= 0
    act.put("userCardList", row)
  for kmf in json_list(status, "knightmareStatusData"):
    row = act.find("userKnightmareFrameList", kmf.get("userKnightmareId", ""))
    if row is not None:
      row["skillPoint"] = kmf.get("kmfSkillPoint", 0)
      act.put("userKnightmareFrameList", row)


def payments(quest_id: int) -> list[Json]:
  """What clearing the stage pays, as questPayedRewardInfoList lists it."""
  return [
    {
      "questId": quest_id,
      "presentType": r["presentType"],
      "itemId": r["genericCode"],
      "quantity": r["itemNum"],
    }
    for r in sorted(REWARDS.get(quest_id, []), key=lambda r: r["num"])
  ]


def pay(act: Action, quest_id: int) -> list[Json]:
  paid = payments(quest_id)
  for reward in paid:
    gacha.give_reward(
      act, f"ITEM_{reward['itemId']}_{reward['quantity']}", 1, now()
    )
  return paid


# Battles -------------------------------------------------------------------


def check_battle(act: Action, quest: Json) -> None:
  """A stage can be fought only while its area is out."""
  row = act.find(AREAS_MODEL, quest.get("areaId") or 0)
  if row is None or row["expeditionAreaStatus"] != SORTIE:
    raise ActionError("遠征エリア", "出撃していないエリアのステージです。")


def win(act: Action, quest: Json, result: Json) -> None:
  """A won stage: it is cleared, pays its rewards the first time, keeps the
  HP, opens the next stage, or clears the area after the last."""
  remember_hp(act, as_json(result.get("expeditionData") or {}))
  area = act.find(AREAS_MODEL, quest["areaId"])
  stage = act.find("userQuestList", quest["questId"])
  if area is None or stage is None:
    return
  if stage["questStatus"] != "CLEARED":
    pay(act, quest["questId"])
    stage["questStatus"] = "CLEARED"
    stage["clearedAt"] = now()
    act.put("userQuestList", stage)
  following = [
    s
    for s in stage_rows(act, quest["areaId"])
    if s["questId"] > quest["questId"]
  ]
  if not following:
    finish_area(act, area)
  elif following[0]["questStatus"] == NOT_PLAYED:
    following[0]["questStatus"] = OPENED
    act.put("userQuestList", following[0])


# Actions -------------------------------------------------------------------


@action("expedition/area/start")
def start(act: Action, body: Body) -> None:
  """Send the area out. It costs one of the day's sorties unless a stage of
  it was cleared already (a returned area continues; a guess)."""
  refresh(act)
  row = area_row(act, body)
  area = AREAS[row["areaId"]]
  if not is_open(area, datetime.now(JAPAN)):
    raise ActionError("遠征エリア", "選択した遠征エリアは開催期間外です。")
  if any(r["expeditionAreaStatus"] == SORTIE for r in act.list(AREAS_MODEL)):
    raise ActionError("遠征エリア", "既に出撃中のエリアがあります。")
  rows = stage_rows(act, row["areaId"])
  if not any(r["questStatus"] == "CLEARED" for r in rows):
    spend_sortie(act)
  if rows and all(r["questStatus"] == NOT_PLAYED for r in rows):
    rows[0]["questStatus"] = OPENED
    act.put("userQuestList", rows[0])
  row["expeditionAreaStatus"] = SORTIE
  row["startedAt"] = now()
  act.put(AREAS_MODEL, row)


@action("expedition/area/return")
def return_(act: Action, body: Body) -> None:
  """Retire from the area (a contributor's description, 2026-12-06; not
  captured): the run is thrown away like a clear but without a payment, the
  stages go back to NOT_PLAYED, the HP carry-over and the expedition decks
  go, the sortie is not given back, and the area can be sent out again. Its
  status is RETURN, from the game's list of statuses (your decision; what
  the real server writes is unknown)."""
  row = area_row(act, body)
  if row["expeditionAreaStatus"] != SORTIE:
    raise ActionError("遠征エリア", "出撃中のエリアではありません。")
  row["expeditionAreaStatus"] = RETURN
  act.put(AREAS_MODEL, row)
  reset_run(act, row["areaId"])


def skip_area(act: Action, body: Body, *, remaining: bool) -> None:
  """Clear an area cleared before without fighting. remaining: pay every
  stage of the run not cleared yet; else only the last stage."""
  row = area_row(act, body)
  if not row.get("clearedAt"):
    raise ActionError("遠征エリア", "クリアしたエリアのみスキップできます。")
  stage_ids = [s["questId"] for s in stages(row["areaId"])]
  if remaining:
    cleared = {
      r["questId"]
      for r in stage_rows(act, row["areaId"])
      if r["questStatus"] == "CLEARED"
    }
    paid_for = [q for q in stage_ids if q not in cleared]
  else:
    paid_for = stage_ids[-1:]
  act.extra["questPayedRewardInfoList"] = [
    paid for quest_id in paid_for for paid in pay(act, quest_id)
  ]
  finish_area(act, row)


@action("expedition/area/skip")
def skip(act: Action, body: Body) -> None:
  """Clear an area that was cleared before, without fighting: pays the last
  stage's rewards only (captured)."""
  skip_area(act, body, remaining=False)


@action("expedition/area/skipAll")
def skip_all(act: Action, body: Body) -> None:
  """Skip the rest of a run (a contributor's description, 2026-12-06; not
  captured): pays the rewards of every stage not cleared yet and ends the
  run. The client calls it for event areas, which we do not offer."""
  skip_area(act, body, remaining=True)


# Pages ---------------------------------------------------------------------


def page_fields(name: str, rows: list[Json]) -> Json:
  """ExpeditionTop's fields about the area that is out."""
  if name != "ExpeditionTop":
    return {}
  out_now = next((r for r in rows if r["expeditionAreaStatus"] == SORTIE), None)
  area = AREAS.get(out_now["areaId"]) if out_now else None
  fields: Json = {
    "isSortie": out_now is not None,
    "isEventSortie": False,
    "isForcedReturn": bool(area and not is_open(area, datetime.now(JAPAN))),
    "isEventForcedReturn": False,
  }
  if out_now:
    fields["sortieAreaId"] = out_now["areaId"]
  return fields
