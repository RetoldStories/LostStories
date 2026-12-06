"""Battles (docs/47-battles.md): battle/start, battle/end, battle/skip.

The client plays the battle; the server hands out the battle data and pays
the result. Verified in the captures of 2026-11-14 to 16 unless marked:
  battle/start {questId, deckType, userCardIdList, userKnightmareFrameIdList}
    answers battle {questData, playerData, affiliationData}, the deck's
    userCardList and userKnightmareFrameList rows, the quest's row and a
    userQuestResultId, and charges nothing; the drops of the run are rolled
    here: a random dropId on the enemies that carry one
  battle/end {userQuestResultId, battleResult} pays one drop per collected
    dropId and, on a win, charges the quest's usedAtp, adds playerExp to the
    player, cardExp and bond points to the deck's pilots, and on the first
    clear pays rewardB, rewardA, rewardS (by rank) as free currency and the
    mission reward once all three missions are done; the cleared row and the
    rows it opens are answered
  battle/skip {questId, usedDailyQuestDropBoostItem, ...} costs a skip item
    and the stamina, rolls the drops directly (the boost item doubles them)
    and answers a battleResult like battle/end
Daily quests (daily.py) are the same battles with a clear limit per daily
type, counted at a win or a skip, and double drops on the type's bonus day.
questData comes from the captured battles ([content] battles, prepare
battles): the waves are server data no client file has, so only captured
quests can be played; others are refused (your decision, 2026-11-18).
playerData is built from the deck (battle_data.py).

The weakened retry (main story, NORMAL; the enemies keep 10 percent of their
HP) happens in the client: battle/start sends playerData.retryWeakenedData
(verified) and battle/end with isRetryWeakened true takes one retry item or
else the Sakuradite, once (a guess: no capture of a retry).

Guesses: which enemies drop and what (rules/battle.toml, I-050); a loss or
retire charges nothing (the help text: spent stamina is returned); a better
rank later pays the rank rewards not yet paid; the start is refused without
enough stamina; skipping needs a cleared quest; only one run is open at a
time; bond levels do not rise (the table is unknown); rank-ups raise MAX_ACP
by levelList's acp and refill stamina (the help text: a rank-up refills).
"""

import json
import string
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from offline_server import (
  challenges,
  daily,
  expedition,
  quests,
  rules,
  stamina,
  training,
)
from offline_server.actions import RANDOM, Action, ActionError, Random, action
from offline_server.battle_data import Master, Unit, player_data
from offline_server.store import new_row_id, now
from offline_server.wire import Body, Json, as_json, json_list, json_obj

FREE_MONEY = "PRESENTED_MONEY"
# Sakuradite in the order it is spent: free, free from events, paid.
MONEY_ORDER = ("PRESENTED_MONEY", "EXTRA_MONEY", "MONEY")
# Open runs: stored per account, never answered (actions.HIDDEN_MODELS).
RUNS = "questResultList"
# Ranks from best to worst, and the reward each pays on its first time.
RANK_REWARDS = (("S", "rewardS"), ("A", "rewardA"), ("B", "rewardB"))
RANK_ORDER = {"S": 3, "A": 2, "B": 1}
DROP_ID_CHARS = string.ascii_letters + string.digits


@dataclass
class BattleData:
  # questId: questData without drops
  quests: dict[int, Json]
  affiliations: list[Any]
  master: Master
  levels: list[Json]


DATA: BattleData | None = None


def configure(path: Path | None, master: Path) -> None:
  """Load the captured battles and the master lists; None turns battles
  off."""
  global DATA
  if path is None or not Path(path).is_file():
    DATA = None
    return
  raw: Json = json.loads(Path(path).read_text(encoding="utf-8"))

  def load(name: str, key: str) -> dict[Any, Json]:
    return {r[key]: r for r in rules.master_list(master, name)}

  DATA = BattleData(
    quests={int(k): v for k, v in raw["quests"].items()},
    affiliations=raw.get("affiliationData") or [],
    master=Master(
      cards=load("cardList", "cardId"),
      parts=load("knightmareFrameCustomizeList", "knightmareFrameCustomizeId"),
      kmfs=load("knightmareFrameList", "knightmareFrameId"),
      charas=load("charaList", "charaId"),
      code_groups=load("affectorCodeGroupList", "affectorCodeGroupId"),
    ),
    levels=rules.master_list(master, "levelList"),
  )


def enabled() -> bool:
  return DATA is not None


def data() -> BattleData:
  if DATA is None:
    raise ActionError("エラー", "バトルは準備中です。")
  return DATA


# Checks --------------------------------------------------------------------


# Quest types a battle can be started for (the others come with their screens).
PLAYABLE_TYPES = quests.OPENED_TYPES | {"EXPEDITION"}


def playable(act: Action, body: Json) -> tuple[Json, Json]:
  """The quest object and the account's row of a quest the player may
  fight: a battle of an opened type with an OPENED or CLEARED row."""
  quest_id = body.get("questId")
  if not isinstance(quest_id, int):
    quest_id = 0
  quest = quests.data().quests.get(quest_id)
  row = act.find("userQuestList", quest_id) if quest else None
  if (
    quest is None
    or row is None
    or row["questStatus"] in (quests.CANDIDATE, "NOT_PLAYED")
    or quest.get("onlyStory")
    or quest["questType"] not in PLAYABLE_TYPES
  ):
    raise ActionError("エラー", "このバトルには出撃できません。")
  return quest, row


def deck_units(act: Action, body: Json) -> list[Unit]:
  cards: list[Any] = json_list(body, "userCardIdList")
  kmfs: list[Any] = json_list(body, "userKnightmareFrameIdList")
  if not cards or len(cards) != len(kmfs):
    raise ActionError("エラー", "部隊の編成が正しくありません。")
  card_rows = {r["userCardId"]: r for r in act.list("userCardList")}
  kmf_rows = {
    r["userKnightmareFrameId"]: r for r in act.list("userKnightmareFrameList")
  }
  parts = {
    r["userKnightmareFrameId"]: r
    for r in act.list("userKnightmareFrameCustomizeList")
    if r.get("selected")
  }
  units: list[Unit] = []
  for card, kmf in zip(cards, kmfs, strict=True):
    if card not in card_rows or kmf not in kmf_rows or kmf not in parts:
      raise ActionError("エラー", "所持していないユニットは編成できません。")
    units.append(Unit(card_rows[card], kmf_rows[kmf], parts[kmf]))
  return units


def check_stamina(act: Action, quest: Json) -> None:
  stamina.refresh(act)
  if stamina.status(act, "ACP")["point"] < (quest.get("usedAtp") or 0):
    raise ActionError("スタミナ不足", "スタミナが足りません。")


# Drops ---------------------------------------------------------------------


def drop_id(rng: Random) -> str:
  return "".join(
    rng.choice(list(DROP_ID_CHARS)) for _ in range(rng.randint(12, 16))
  )


def pick_weighted(pool: list[Json], kinds: dict[str, int], rng: Random) -> Json:
  """One entry of the pool: each kind of item (by code prefix, as in the
  rules; an item of no listed kind is a kind of its own, weight 1) has its
  share, split equally between its distinct items."""

  def kind(entry: Json) -> str:
    code: str = entry["genericCode"]
    return next((p for p in kinds if code.startswith(p)), code)

  items = list({e["genericCode"]: e for e in pool}.values())
  size = {k: sum(1 for e in items if kind(e) == k) for k in map(kind, items)}
  return rng.choices(
    items, weights=[kinds.get(kind(e), 1) / size[kind(e)] for e in items]
  )[0]


def roll_drop(quest: Json, rng: Random) -> Json | None:
  """One enemy's drop ({code, num}) or None. Daily quests use their own
  measured chance and item shares, the others equal weights (guesses)."""
  r = rules.current().battle
  daily_quest = daily.is_daily(quest)
  if rng.randrange(1000) >= (
    r.daily_drop_chance if daily_quest else r.drop_chance
  ):
    return None
  pool = [
    e
    for e in json_list(quest, "uniqueQuestDropRewardList")
    if e.get("genericCode") != "MISS" and e.get("presentType") == "ITEM"
  ]
  if not pool:
    return None
  pick = (
    pick_weighted(pool, r.daily_drop_weights, rng)
    if daily_quest
    else rng.choice(pool)
  )
  return {"code": pick["genericCode"], "num": pick.get("num") or 1}


def spawns(quest_data: Json) -> list[Json]:
  """The wave events that put an enemy on the field."""
  return [
    event
    for wave in json_list(quest_data, "waveData")
    for event in json_list(wave, "waveEventData")
    if event.get("npcId")
  ]


def with_drops(
  quest_data: Json, quest: Json, rng: Random
) -> tuple[Json, dict[str, Json]]:
  """A copy of questData with dropIds on the enemies that carry a drop,
  and the drops by id."""
  out: Json = json.loads(json.dumps(quest_data))
  drops: dict[str, Json] = {}
  for event in spawns(out):
    drop = roll_drop(quest, rng)
    if drop is not None:
      event["dropId"] = drop_id(rng)
      drops[event["dropId"]] = drop
  return out, drops


# Rewards -------------------------------------------------------------------


def add_item(act: Action, item_id: str, num: int) -> None:
  row = act.find("userItemList", item_id) or {
    "itemId": item_id,
    "environmentId": "COMMON",
    "quantity": 0,
    "total": 0,
    "createdAt": now(),
  }
  if row["quantity"] + num < 0:
    raise ActionError("エラー", "アイテムが足りません。")
  row["quantity"] += num
  act.put("userItemList", row)


def pay_drops(act: Action, drops: list[Json], times: float = 1) -> list[Json]:
  """Give the drops, each multiplied by times; the rewardList entries."""
  rewards: list[Json] = []
  for drop in drops:
    num = round(drop["num"] * times)
    add_item(act, drop["code"], num)
    rewards.append({"type": "ITEM", "code": drop["code"], "num": num})
  return rewards


def player_exp(act: Action, amount: int) -> None:
  """Add player experience; a rank-up raises MAX_ACP by the new ranks' acp
  and refills stamina (inferred)."""
  levels = data().levels
  user = act.get("gameUser") or {}
  experience: int = (user.get("experience") or 0) + amount
  rank: int = user.get("rank") or 1
  old = rank
  while rank < len(levels) and levels[rank]["experience"] <= experience:
    rank += 1
  fields: Json = {"experience": experience}
  if rank != old:
    fields.update(
      rank=rank,
      totalExpForCurrentLevel=levels[rank - 1]["experience"],
      totalExpForNextLevel=levels[min(rank, len(levels) - 1)]["experience"],
    )
    cap = act.find("userStatusList", "MAX_ACP")
    acp = act.find("userStatusList", "ACP")
    if cap is not None and acp is not None:
      cap["point"] += sum(
        levels[r - 1].get("acp", 0) for r in range(old + 1, rank + 1)
      )
      act.put("userStatusList", cap)
      if acp["point"] < cap["point"]:
        acp.update(point=cap["point"], checkedAt=now())
        act.put("userStatusList", acp)
  act.update("gameUser", **fields)


def deck_exp(act: Action, units: list[Unit], quest: Json) -> None:
  """cardExp (training's level table, if loaded) and bond points."""
  bonds = (quest.get("bondsExp") or 0) * rules.current().battle.bonds_factor
  cards = data().master.cards
  for unit in units:
    row = act.find("userCardList", unit.card["userCardId"])
    card = cards.get(row["cardId"]) if row else None
    if row is None or card is None:
      continue
    if training.enabled() and quest.get("cardExp"):
      row = training.gain_exp(row, card, quest["cardExp"])
    if bonds and row.get("bondsLevel", 0) < card["rarity"].get(
      "maxBondsLevel", 0
    ):
      row["bondsPoint"] = row.get("bondsPoint", 0) + bonds
    act.put("userCardList", row)


def cleared_row(row: Json, quest: Json, result: Json, at: str) -> Json:
  """The quest's row after a win; pays the rank and mission rewards not
  paid yet."""
  rank = result.get("clearRank")
  rank = rank if rank in RANK_ORDER else "B"
  old = row.get("bestQuestRank", "NONE")
  best = rank if RANK_ORDER[rank] > RANK_ORDER.get(old, 0) else old
  out: Json = {
    "questId": row["questId"],
    "questStatus": "CLEARED",
    "bestQuestRank": best,
  }
  for i in (1, 2, 3):
    out[f"clearedMission{i}"] = bool(
      row.get(f"clearedMission{i}") or result.get(f"isAchieveMission{i}")
    )
  for letter, _ in reversed(RANK_REWARDS):
    field = f"reward{letter}ReceivedAt"
    if row.get(field) or RANK_ORDER[letter] <= RANK_ORDER[best]:
      out[field] = row.get(field) or at
  if row.get("rewardMissionCompleteReceivedAt") or all(
    out[f"clearedMission{i}"] for i in (1, 2, 3)
  ):
    out["rewardMissionCompleteReceivedAt"] = (
      row.get("rewardMissionCompleteReceivedAt") or at
    )
  out["clearedAt"] = row.get("clearedAt") or at
  out["createdAt"] = row["createdAt"]
  return out


def pay_clear(act: Action, before: Json, after: Json, quest: Json) -> None:
  money = sum(
    quest.get(reward) or 0
    for letter, reward in RANK_REWARDS
    if after.get(f"reward{letter}ReceivedAt")
    and not before.get(f"reward{letter}ReceivedAt")
  )
  if money:
    add_item(act, FREE_MONEY, money)
  item = quest.get("questMissionCompleteItemId")
  if (
    item
    and after.get("rewardMissionCompleteReceivedAt")
    and not before.get("rewardMissionCompleteReceivedAt")
  ):
    add_item(act, item, quest.get("questMissionCompleteItemNum") or 1)


def chapter_damage(act: Action, quest: Json, damage: object) -> None:
  row = act.find("userChapterList", quest.get("chapterId") or 0)
  if (
    row is not None
    and isinstance(damage, int)
    and damage > row.get("maxDamage", 0)
  ):
    row["maxDamage"] = damage
    act.put("userChapterList", row)


def win(act: Action, quest: Json, units: list[Unit]) -> None:
  """Everything a win pays besides the drops."""
  stamina.refresh(act)
  acp = stamina.status(act, "ACP")
  acp["point"] = max(0, acp["point"] - (quest.get("usedAtp") or 0))
  act.put("userStatusList", acp)
  player_exp(act, quest.get("playerExp") or 0)
  deck_exp(act, units, quest)


# The weakened retry --------------------------------------------------------


def quantity(act: Action, item_id: str) -> int:
  row = act.find("userItemList", item_id)
  return row["quantity"] if row else 0


def retry_weakened_data(act: Action) -> Json:
  """playerData.retryWeakenedData: what the account has and what the retry
  costs (verified in six captured starts: RETRY_KEY, MONEY, and
  PRESENTED_MONEY plus EXTRA_MONEY, 44,320 + 2,300 = 46,620)."""
  rule = rules.current().battle
  return {
    "retryItemTotalNum": quantity(act, rule.retry_item),
    "retryItemConsumptionNum": rule.retry_item_cost,
    "moneyTotalNum": quantity(act, "MONEY"),
    "presentMoneyTotalNum": sum(
      quantity(act, i) for i in MONEY_ORDER if i != "MONEY"
    ),
    "consumptionNum": rule.retry_money_cost,
  }


def charge_retry(act: Action) -> None:
  """A run that was retried weakened costs one retry item, or else the
  Sakuradite, once (your decision, 2026-11-19; the real charge was never
  captured: the client sends no request when the retry is confirmed, so
  the flag in battle/end is where it is taken, inferred)."""
  rule = rules.current().battle
  if quantity(act, rule.retry_item) >= rule.retry_item_cost:
    add_item(act, rule.retry_item, -rule.retry_item_cost)
    return
  cost = rule.retry_money_cost
  if sum(quantity(act, i) for i in MONEY_ORDER) < cost:
    raise ActionError("エラー", "リトライに必要なアイテムが足りません。")
  for item_id in MONEY_ORDER:
    used = min(quantity(act, item_id), cost)
    if used:
      add_item(act, item_id, -used)
      cost -= used


# Actions -------------------------------------------------------------------


@action("battle/start")
def start(act: Action, body: Body, rng: Random = RANDOM) -> None:
  body = as_json(body)
  quest, row = playable(act, body)
  quest_data = data().quests.get(quest["questId"])
  if quest_data is None:
    raise ActionError("エラー", "このバトルは準備中です。")
  units = deck_units(act, body)
  daily.check(act, quest)
  if quest["questType"] == "EXPEDITION":
    expedition.check_battle(act, quest)
  check_stamina(act, quest)
  battle_quest, drops = with_drops(quest_data, quest, rng)
  game_user = act.get("gameUser") or {}
  ranks = {
    r["attribute"]: r.get("level", 1)
    for r in act.list("userCardAttributeRankList")
  }
  closed = str(game_user.get("closeFunctions") or "")
  player = player_data(
    data().master,
    units,
    sex=game_user.get("sex") or "MALE",
    ranks=ranks,
    quest_row=row,
    close_functions=[f for f in closed.split(",") if f],
  )
  player["retryWeakenedData"] = retry_weakened_data(act)
  battle = {
    "questData": battle_quest,
    "playerData": player,
    "affiliationData": data().affiliations,
  }
  # One open run per account: an unfinished one is dropped.
  for old in act.list(RUNS):
    act.delete(RUNS, old["userQuestResultId"])
  run_id = new_row_id()
  act.put(
    RUNS,
    {
      "userQuestResultId": run_id,
      "questId": quest["questId"],
      "drops": drops,
      # The drop boost item is used up when the run is won (a guess); the
      # flag counts only if the account has the item.
      "boost": bool(body.get("usedDailyQuestDropBoostItem"))
      and quantity(act, rules.current().battle.boost_item) > 0,
      "userCardIdList": [u.card["userCardId"] for u in units],
      "userKnightmareFrameIdList": [
        u.kmf["userKnightmareFrameId"] for u in units
      ],
      "createdAt": now(),
    },
  )
  for unit in units:
    act.put("userCardList", unit.card)
    act.put("userKnightmareFrameList", unit.kmf)
  act.put("userQuestList", row)
  act.extra["battle"] = battle
  act.extra["userQuestResultId"] = run_id


def battle_result(
  result: Json, drop_ids: list[str], rewards: list[Json]
) -> Json:
  """The battleResult answer: the client's, with the rewards after the
  dropIds (as captured)."""
  out: Json = {}
  for key, value in result.items():
    if key == "dropIdList":
      continue
    out[key] = value
    if key == "clearRank":
      out["dropIdList"] = drop_ids
      out["rewardList"] = rewards
  out.setdefault("dropIdList", drop_ids)
  out.setdefault("rewardList", rewards)
  out["enabledSkipForEventResult"] = False
  return out


@action("battle/end")
def end(act: Action, body: Body) -> None:
  body = as_json(body)
  run_id = body.get("userQuestResultId")
  run = act.find(RUNS, run_id) if isinstance(run_id, str) else None
  if run is None:
    raise ActionError("エラー", "バトルの情報が見つかりません。")
  act.delete(RUNS, run["userQuestResultId"])
  quest = quests.data().quests.get(run["questId"])
  row = act.find("userQuestList", run["questId"])
  if quest is None or row is None:
    raise ActionError("エラー", "このバトルは終了できません。")
  result = json_obj(body, "battleResult")
  if result.get("isRetryWeakened") is True:
    charge_retry(act)
  drop_ids: list[str] = []
  rewards: list[Json] = []
  if result.get("result") == "WIN":
    collected = [
      d for d in json_list(result, "dropIdList") if d in run["drops"]
    ]
    drop_ids = list(dict.fromkeys(collected))
    boost = rules.current().battle
    times = daily.coefficient(quest)
    if run.get("boost") and quantity(act, boost.boost_item) > 0:
      add_item(act, boost.boost_item, -1)
      # Not multiplied: on a bonus day the real server paid the boost's factor
      # once, not twice (captured 2026-11-29: 511 on a Sunday).
      times = max(times, boost.boost_multiplier)
    rewards = pay_drops(act, [run["drops"][d] for d in drop_ids], times)
    units = [
      Unit(card, kmf, {})
      for card, kmf in zip(
        [act.find("userCardList", c) or {} for c in run["userCardIdList"]],
        [
          act.find("userKnightmareFrameList", k) or {}
          for k in run["userKnightmareFrameIdList"]
        ],
        strict=True,
      )
      if card and kmf
    ]
    win(act, quest, units)
    defeats = result.get("defeatCount")
    challenges.count_clear(
      act, quest, defeats if isinstance(defeats, int) else 0
    )
    if quest["questType"] == "EXPEDITION":
      expedition.win(act, quest, result)
    else:
      done = cleared_row(row, quest, result, now())
      pay_clear(act, row, done, quest)
      act.put("userQuestList", done)
      daily.count_clear(act, quest)
      chapter_damage(
        act,
        quest,
        json_obj(result, "battleResultDetailData").get("maxDamage"),
      )
    quests.refresh(act)
  act.extra["battleResult"] = battle_result(result, drop_ids, rewards)


@action("battle/skip")
def skip(act: Action, body: Body, rng: Random = RANDOM) -> None:
  body = as_json(body)
  quest, row = playable(act, body)
  if row["questStatus"] != "CLEARED":
    raise ActionError("エラー", "クリアしたバトルのみスキップできます。")
  quest_data = data().quests.get(quest["questId"])
  if quest_data is None:
    raise ActionError("エラー", "このバトルは準備中です。")
  units = deck_units(act, body)
  daily.check(act, quest)
  check_stamina(act, quest)
  r = rules.current().battle
  add_item(act, r.skip_item, -1)
  times = daily.coefficient(quest)
  if body.get("usedDailyQuestDropBoostItem"):
    add_item(act, r.boost_item, -1)
    # Not multiplied: on a bonus day the real server paid the boost's factor
    # once, not twice (captured 2026-11-29: 511 on a Sunday).
    times = max(times, r.boost_multiplier)
  _, drops = with_drops(quest_data, quest, rng)
  rewards = pay_drops(act, list(drops.values()), times)
  win(act, quest, units)
  daily.count_clear(act, quest)
  challenges.count_clear(act, quest, 0)
  act.put("userQuestList", row)
  act.extra["battleResult"] = {
    "result": "WIN",
    "isAchieveMission1": False,
    "isAchieveMission2": False,
    "isAchieveMission3": False,
    "clearRank": "INVALID",
    "dropIdList": list(drops),
    "rewardList": rewards,
    "usedPlayerSkill": False,
    "enabledSkipForEventResult": False,
  }
