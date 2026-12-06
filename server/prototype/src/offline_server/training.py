"""Training (docs/42-training.md): rooms, the training actions, card levels.

Room definitions, the card experience table (expArr) and the stat growth
table come from [content] training, a file made by `cgls server
training` from a capture and the web app's CardUtil.js. Without it the
rooms are not offered and the actions answer an error.

Rules, from the capture of 2026-11-15 unless marked as guesses:
  experience per card = trainingRewardExp (100) x hours x the room's rarity
    and pilot type bonus factors x the result factor (GOOD 1, GREAT 1.5,
    EXCELLENT 3); the result is drawn when collecting (odds 70 / 25 / 5, a
    guess); factors and odds are rules (rules/training.toml)
  item drops: one roll per hour and item at dropRate per mille (a guess that
    fits the three captured results); they go straight into userItemList
  finishing early costs one SKIP_TRAINING per room
  card stats after a level-up: CardUtil.afterParameterCheck (exact);
    strength: master strength scaled by the client's strength formula
    (approximate, see the docs)
Room rows are made when a page reads userTrainingList, as the real server
does, and opened once their condition (CONDITIONS) holds.
"""

import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from offline_server import rules
from offline_server.actions import RANDOM, Action, ActionError, Random, action
from offline_server.store import now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

HOURS = {
  "ONE_HOUR": 1,
  "THREE_HOUR": 3,
  "SIX_HOUR": 6,
  "NINE_HOUR": 9,
  "TWELVE_HOUR": 12,
}
# openConditionGroupId: the check behind the room's open text. Only the texts
# are known (main story 2-22 cleared, player rank 20 and 40).
CONDITIONS = {
  105: ("quest", 102022),
  107: ("rank", 20),
  108: ("rank", 40),
}
SKIP_ITEM = "SKIP_TRAINING"
# Status of an open, idle room that never trained: a guess, the client shows
# any status but TRAINING, IMMEDIATE and NOT_OPENED as free.
OPENED = "OPENED"
RARITY_LEVEL = {"RARE_ONE": 1, "RARE_TWO": 2, "RARE_THREE": 3, "RARE_FOUR": 4}
ATTRIBUTE_FIELD = {
  "KNIGHT": "pilotTypeBonusKnight",
  "ROOK": "pilotTypeBonusRook",
  "BISHOP": "pilotTypeBonusBishop",
  "QUEEN": "pilotTypeBonusQueen",
  "KING": "pilotTypeBonusKing",
  "STAR": "pilotTypeBonusStar",
}
# Boost codes of revisions and level bonuses, to card fields (CardUtil.js).
BOOSTS = {
  "HP": "hp",
  "DEFENSE_ADJUST": "defenseAdjust",
  "AVOID_RATE": "avoidRate",
  "BLOCK_NUM": "blockNum",
  "NEAR_ATTACK_ADJUST": "nearAttackAdjust",
  "NEAR_HIT_ACCURACY": "nearHitAccuracy",
  "NEAR_ATTACK_INTERVAL": "nearAttackInterval",
  "FAR_ATTACK_ADJUST": "farAttackAdjust",
  "FAR_HIT_ACCURACY": "farHitAccuracy",
  "FAR_ATTACK_INTERVAL": "farAttackInterval",
  "COST": "cost",
  "RELOCATION_TIME": "relocationTime",
}
# Boosts that lower a value.
LOWER = {"cost", "relocationTime", "nearAttackInterval", "farAttackInterval"}
GROWN = {
  "hp": "HP",
  "defenseAdjust": "DEF",
  "nearAttackAdjust": "NEAR",
  "farAttackAdjust": "FAR",
}


@dataclass
class TrainingData:
  rooms: dict[int, Json]
  # Total experience per level, by rarity code
  exp: dict[str, list[int]]
  # Growth factors by growthType
  growth: dict[str, Json]
  cards: dict[int, Json]
  items: dict[str, Json]


DATA: TrainingData | None = None


def configure(path: Path | None, master: Path) -> None:
  """Load the training data and the master lists it needs; None turns
  training off."""
  global DATA
  if path is None or not Path(path).is_file():
    DATA = None
    return
  raw: Json = json.loads(Path(path).read_text(encoding="utf-8"))

  def load(name: str) -> list[Json]:
    return rules.master_list(master, name)

  DATA = TrainingData(
    rooms={r["trainingRoomId"]: r for r in raw["rooms"]},
    exp=raw["expArr"],
    growth=raw["growth"],
    cards={c["cardId"]: c for c in load("cardList")},
    items={i["itemId"]: i for i in load("itemList")},
  )


def enabled() -> bool:
  return DATA is not None


def data() -> TrainingData:
  if DATA is None:
    raise ActionError("エラー", "訓練は準備中です。")
  return DATA


# Rooms ---------------------------------------------------------------------


def is_open(act: Action, room: Json) -> bool:
  kind, value = CONDITIONS.get(room["openConditionGroupId"], ("", 0))
  if kind == "rank":
    return (act.get("gameUser") or {}).get("rank", 0) >= value
  if kind == "quest":
    quest = act.find("userQuestList", value)
    return quest is not None and quest.get("questStatus") == "CLEARED"
  return False


def new_row(room_id: int, created: str) -> Json:
  return {
    "trainingRoomId": room_id,
    "rarityBonus1Lv": 0,
    "rarityBonus2Lv": 0,
    "rarityBonus3Lv": 0,
    "rarityBonus4Lv": 0,
    **dict.fromkeys(ATTRIBUTE_FIELD.values(), 0),
    "status": "NOT_OPENED",
    "opened": False,
    "createdAt": created,
    "payedRewardCodeList": [],
  }


def refresh(act: Action) -> None:
  """Make missing room rows and open those whose condition now holds."""
  if DATA is None:
    return
  for room_id, room in DATA.rooms.items():
    found = act.find("userTrainingList", room_id)
    fresh = found is None
    row = new_row(room_id, now()) if found is None else found
    if row["status"] == "NOT_OPENED" and is_open(act, room):
      row.update(status=OPENED, opened=True)
    elif not fresh:
      continue
    act.put("userTrainingList", with_room(row))


def with_room(row: Json) -> Json:
  return {**row, "trainingRoom": data().rooms[row["trainingRoomId"]]}


def room_row(act: Action, body: Json) -> Json:
  room_id = body.get("trainingRoomId")
  row = (
    act.find("userTrainingList", room_id)
    if isinstance(room_id, int | str)
    else None
  )
  if row is None or row["status"] == "NOT_OPENED":
    raise ActionError("エラー", "このROOMは利用できません。")
  return row


def finished(row: Json, at: datetime) -> bool:
  if row["status"] == "IMMEDIATE":
    return True
  return row["status"] == "TRAINING" and at >= parse(
    row["scheduledCompletionTime"]
  )


def parse(text: str) -> datetime:
  return datetime.fromisoformat(text)


def pilots(row: Json) -> list[str]:
  return [
    row[f"userCardId{i}"] for i in range(1, 6) if row.get(f"userCardId{i}")
  ]


# Items ---------------------------------------------------------------------


def change_item(act: Action, item_id: str, delta: int) -> None:
  row = act.find("userItemList", item_id) or {
    "itemId": item_id,
    "environmentId": "COMMON",
    "quantity": 0,
    "total": 0,
    "createdAt": now(),
  }
  if row["quantity"] + delta < 0:
    name = data().items.get(item_id, {}).get("name", item_id)
    raise ActionError("エラー", f"{name}が足りません。")
  row["quantity"] += delta
  act.put("userItemList", row)


def reward(item_id: str, num: int) -> Json:
  return {
    "rewardCode": f"ITEM_{item_id}_{num}",
    "presentType": "ITEM",
    "genericCode": item_id,
    "num": num,
    "present": {
      "presentType": "ITEM",
      "quantity": num,
      "itemId": item_id,
      "displayName": data().items.get(item_id, {}).get("name", item_id),
    },
    "empty": False,
  }


def drops(room: Json, hours: int, rng: Random) -> list[tuple[str, int]]:
  """Item drops: one roll per hour and item (a guess)."""
  out: list[tuple[str, int]] = []
  r = room["trainingReward"]
  for i in range(1, 4):
    item_id = r.get(f"genericCode{i}")
    if not item_id:
      continue
    rolls = sum(rng.randrange(1000) < r[f"dropRate{i}"] for _ in range(hours))
    if rolls:
      out.append((item_id, rolls * r.get(f"itemNum{i}", 1)))
  return out


# Card levels and stats -----------------------------------------------------


def correction(room: Json, kind: str, level: int) -> float:
  return next(
    (
      x["trainingCorrectionValue"]
      for x in room["trainingReinforcements"]
      if x["bonusReinforcementType"] == kind and x["trainingLevel"] == level
    ),
    1.0,
  )


def bonus(row: Json, card: Json) -> float:
  room = data().rooms[row["trainingRoomId"]]
  rarity = card["rarity"]
  rare = correction(
    room,
    rarity["bonusReinforcementType"],
    row.get(f"rarityBonus{rarity['rarityNum']}Lv", 0),
  )
  field = ATTRIBUTE_FIELD.get(str(card.get("attribute")))
  return rare * correction(room, "ATTRIBUTE", row.get(field, 0) if field else 0)


def boosts(card: Json, level: int, revision: int) -> dict[str, int]:
  add = dict.fromkeys(BOOSTS.values(), 0)
  for r in range(1, revision + 1):
    group = card["revisionGroup"][f"revision{r}"]
    t = 1
    while group.get(f"boostCode{t}"):
      field = BOOSTS.get(group[f"boostCode{t}"])
      if field:
        add[field] += abs(int(group[f"boostValue{t}"]))
      t += 1
  for b in json_list(json_obj(card, "cardLevelBonus"), "boostList"):
    if level >= b["level"] and b["boostCode"] in BOOSTS:
      add[BOOSTS[b["boostCode"]]] += abs(int(b["value"]))
  return add


def stats(card: Json, level: int, revision: int) -> dict[str, int]:
  """A card's stats at a level (CardUtil.afterParameterCheck)."""
  f = (level - 1) / 98 * 2.3
  growth = data().growth[card["growthType"]]
  add = boosts(card, level, revision)
  out: dict[str, int] = {}
  for field in BOOSTS.values():
    base: float = card[field]
    if field in GROWN:
      base += base * (10 * f) * (10 * growth[GROWN[field]]) / 100
    out[field] = math.floor(
      base - add[field] if field in LOWER else base + add[field]
    )
  return out


def power(s: dict[str, int]) -> float:
  """The client's strength formula (P in DeckFormation.js), unrounded."""
  t = "near" if s["nearAttackAdjust"] >= s["farAttackAdjust"] else "far"
  attack = 300 * s[f"{t}AttackAdjust"] / 1000
  value = (
    attack * (1 + 1000 / s[f"{t}AttackInterval"])
    + 300 * s["defenseAdjust"] / 3000
    + s["hp"] / 3
  )
  value *= 1 + 0.02 * max(s["blockNum"] - 1, 0)
  return value / max(s["cost"] ** (1 / 3), 1)


def restat(row: Json, card: Json) -> Json:
  """The card row with the stats and strength of its level and revision."""
  grown = stats(card, row["level"], row.get("revision", 0))
  strength = math.floor(
    card["strength"] * power(grown) / power(stats(card, 1, 0))
  )
  return {**row, **grown, "strength": strength}


def level_skills(row: Json, card: Json, reached: int) -> Json:
  """The skill fields a pilot gets for the levels between its level and
  `reached`: the level bonus raises a skill level or unlocks the second skill
  (verified on 43 captured level-ups)."""
  out: Json = {}
  for b in json_list(json_obj(card, "cardLevelBonus"), "boostList"):
    if not row["level"] < b["level"] <= reached:
      continue
    if b["boostCode"] == "CARD_SKILL_LEVEL_UP":
      skill, added = b["value"].split(",")
      field = f"cardSkillLevel{skill}"
      out[field] = out.get(field, row[field]) + int(added)
    elif b["boostCode"] == "CARD_SKILL_UNLOCK":
      out[f"cardSkillLocked{b['value']}"] = False
  return out


def gain_exp(row: Json, card: Json, amount: int) -> Json:
  """The card row after gaining experience: level, experience, skills and
  stats."""
  table = data().exp[card["rarity"]["rarity"]]
  cap: int = card["rarity"]["maxCardLevelList"][row.get("lbCount", 0)]
  level: int = row["level"]
  had: int = row["experience"]
  total = table[level - 1] + had + amount
  while level < cap and level < len(table) and table[level] <= total:
    level += 1
  experience = 0 if level >= cap else total - table[level - 1]
  out: Json = {
    **row,
    **level_skills(row, card, level),
    "level": level,
    "experience": experience,
  }
  return restat(out, card) if level != row["level"] else out


# Actions -------------------------------------------------------------------


def collect(act: Action, row: Json, at: str, rng: Random) -> None:
  gd = data()
  room = gd.rooms[row["trainingRoomId"]]
  hours = HOURS[row["timeType"]]
  r = rules.current().training
  grade = rng.choices(list(r.odds), weights=list(r.odds.values()))[0]
  base = (
    room["trainingReward"]["trainingRewardExp"] * hours * r.multipliers[grade]
  )
  for user_card_id in pilots(row):
    card_row = act.find("userCardList", user_card_id)
    if card_row is None:
      continue
    card = gd.cards[card_row["cardId"]]
    gained = math.floor(base * bonus(row, card))
    act.put("userCardList", gain_exp(card_row, card, gained))
  got = drops(room, hours, rng)
  for item_id, num in got:
    change_item(act, item_id, num)
  row.update(
    status="COMPLETION",
    completionStatus=grade,
    receivedAt=at,
    payedRewardCodeList=[reward(i, n) for i, n in got],
  )
  act.put("userTrainingList", with_room(row))


@action("training/start")
def start(act: Action, body: Body) -> None:
  data()
  body = as_json(body)
  row = room_row(act, body)
  if row["status"] in ("TRAINING", "IMMEDIATE"):
    raise ActionError("エラー", "このROOMは訓練中です。")
  hours = HOURS.get(str(body.get("trainingTimeType")))
  ids: list[str] = json_list(body, "userCardIdList")
  if hours is None or not 1 <= len(ids) <= 5:
    raise ActionError("エラー", "訓練の内容が正しくありません。")
  busy = {
    i
    for r in act.list("userTrainingList")
    if r["trainingRoomId"] != row["trainingRoomId"]
    and r["status"] in ("TRAINING", "IMMEDIATE")
    for i in pilots(r)
  }
  for user_card_id in ids:
    if act.find("userCardList", user_card_id) is None or user_card_id in busy:
      raise ActionError("エラー", "このパイロットは訓練できません。")
  started = now()
  for i in range(1, 6):
    row.pop(f"userCardId{i}", None)
  row.update({f"userCardId{i}": c for i, c in enumerate(ids, 1)})
  row.update(
    status="TRAINING",
    timeType=body["trainingTimeType"],
    startedAt=started,
    scheduledCompletionTime=(
      parse(started) + timedelta(hours=hours)
    ).isoformat(),
    payedRewardCodeList=[],
  )
  act.put("userTrainingList", with_room(row))


def finish_early(act: Action, row: Json) -> None:
  if row["status"] != "TRAINING":
    raise ActionError("エラー", "このROOMは訓練中ではありません。")
  change_item(act, SKIP_ITEM, -1)
  row["status"] = "IMMEDIATE"
  act.put("userTrainingList", with_room(row))


@action("training/immediate")
def immediate(act: Action, body: Body) -> None:
  data()
  finish_early(act, room_row(act, as_json(body)))


@action("training/immediateAll")
def immediate_all(act: Action, body: Body) -> None:
  data()
  at = parse(now())
  for row in act.list("userTrainingList"):
    if row["status"] == "TRAINING" and not finished(row, at):
      finish_early(act, row)


@action("training/complete")
def complete(act: Action, body: Body, rng: Random = RANDOM) -> None:
  data()
  row = room_row(act, as_json(body))
  at = now()
  if not finished(row, parse(at)):
    raise ActionError("エラー", "訓練はまだ終わっていません。")
  collect(act, row, at, rng)


@action("training/completeAll")
def complete_all(act: Action, body: Body, rng: Random = RANDOM) -> None:
  data()
  at = now()
  for row in sorted(
    act.list("userTrainingList"), key=lambda r: r["trainingRoomId"]
  ):
    if finished(row, parse(at)):
      collect(act, row, at, rng)


@action("training/reset")
def reset(act: Action, body: Body) -> None:
  data()
  row = room_row(act, as_json(body))
  if row["status"] in ("TRAINING", "IMMEDIATE"):
    raise ActionError("エラー", "このROOMは訓練中です。")
  for i in range(1, 6):
    row.pop(f"userCardId{i}", None)
  act.put("userTrainingList", with_room(row))


def level_up(act: Action, body: Json, kind: str, field: str) -> None:
  row = room_row(act, body)
  room = data().rooms[row["trainingRoomId"]]
  step = next(
    (
      x
      for x in room["trainingReinforcements"]
      if x["bonusReinforcementType"] == kind
      and x["trainingLevel"] == row.get(field, 0) + 1
    ),
    None,
  )
  if step is None:
    raise ActionError("エラー", "訓練ボーナスが最大まで上がっています。")
  for i in range(1, 4):
    item_id = step.get(f"trainingReinforcedMaterial{i}")
    if item_id:
      change_item(act, item_id, -step[f"trainingReinforcedMaterialCount{i}"])
  row[field] = row.get(field, 0) + 1
  act.put("userTrainingList", with_room(row))


@action("training/rarityBonusLvUp")
def rarity_bonus(act: Action, body: Body) -> None:
  data()
  body = as_json(body)
  rarity = str(body.get("rarity"))
  if rarity not in RARITY_LEVEL:
    raise ActionError("エラー", "強化の内容が正しくありません。")
  level_up(act, body, rarity, f"rarityBonus{RARITY_LEVEL[rarity]}Lv")


@action("training/pilotBonusLvUp")
def pilot_bonus(act: Action, body: Body) -> None:
  data()
  body = as_json(body)
  field = ATTRIBUTE_FIELD.get(str(body.get("attribute")))
  if field is None:
    raise ActionError("エラー", "強化の内容が正しくありません。")
  level_up(act, body, "ATTRIBUTE", field)
