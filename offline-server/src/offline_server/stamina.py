"""Stamina (スタミナ, the ACP status, docs/33-actions.md): the time refill, pizza
and Sakuradite.

Verified in the in-game help (js/user/HelpArrays.js), the stamina popup
(js/view/user/ApCurePopupView.js, js/view/user/GlobalHeaderView.js) and the
capture of 2026-11-16 unless marked:
  time refill: periodicPoint (1) every checkPeriod (6) minutes from checkedAt,
    only below MAX_ACP; the client counts the same itself, so checkedAt stays
    on the last refill step
  item/use {itemId, num}: CURE_AP_50 ピザ（小） +50, CURE_AP_100 ピザ（大） +100
    each; refused at full stamina; may end above MAX_ACP
  money/use {num: 1}: 100 Sakuradite, refused at full stamina and after 30 a
    day (gameUser.useMoneyDailyApCureCount, reset when
    useMoneyDailyApCureAt is before today 0:00 Japan time); refills stamina
    fully but by at least 100 (the user's player knowledge, 2026-11-16)
Guesses: the answers of money/use (never captured: the changed rows, as for
item/use), the order of the Sakuradite paid (free first, as the gacha).
Charging stamina for quests and the refill on a rank-up belong to the quest
actions, not built yet.
"""

from datetime import datetime, timedelta

from offline_server.actions import Action, ActionError, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json

# Refill step when the row has none (the real account's ACP row).
CHECK_PERIOD = 6
PERIODIC_POINT = 1
CURE_ITEMS = {"CURE_AP_50": 50, "CURE_AP_100": 100}
MONEY_COST = 100
MONEY_REFILL_MIN = 100
MONEY_DAILY_LIMIT = 30


def parse(text: str) -> datetime:
  return datetime.fromisoformat(text)


def status(act: Action, status_id: str) -> Json:
  row = act.find("userStatusList", status_id)
  if row is None:
    raise ActionError("エラー", "スタミナの情報がありません。")
  return row


def refresh(act: Action, at: datetime | None = None) -> None:
  """Add the time refill since checkedAt to the ACP row."""
  at = at or parse(now())
  acp = act.find("userStatusList", "ACP")
  cap = act.find("userStatusList", "MAX_ACP")
  if acp is None or cap is None:
    return
  period = acp.get("checkPeriod") or CHECK_PERIOD
  step = acp.get("periodicPoint") or PERIODIC_POINT
  point: int = acp["point"]
  maximum: int = cap["point"]
  checked = parse(acp["checkedAt"]) if acp.get("checkedAt") else at
  if point >= maximum:
    # No refill at or above the maximum; the next one counts from now.
    changed = acp.get("checkedAt") is None
    checked = at
  else:
    steps = int((at - checked).total_seconds() // (period * 60))
    changed = steps > 0
    if steps:
      point = min(maximum, point + steps * step)
      checked = (
        at if point >= maximum else checked + timedelta(minutes=steps * period)
      )
  if changed or acp.get("checkPeriod") != period:
    acp.update(
      point=point,
      checkPeriod=period,
      periodicPoint=step,
      checkedAt=checked.isoformat(timespec="microseconds"),
    )
    act.put("userStatusList", acp)


def add(act: Action, amount: int) -> None:
  """Raise stamina by amount, also above the maximum."""
  acp = status(act, "ACP")
  acp["point"] += amount
  if acp["point"] >= status(act, "MAX_ACP")["point"]:
    acp["checkedAt"] = now()
  act.put("userStatusList", acp)


def check_not_full(act: Action) -> None:
  refresh(act)
  if status(act, "ACP")["point"] >= status(act, "MAX_ACP")["point"]:
    raise ActionError("スタミナ回復", "スタミナが既に全回復しています。")


@action("item/use")
def use_item(act: Action, body: Body) -> None:
  body = as_json(body)
  item_id = body.get("itemId")
  num = body.get("num")
  if not isinstance(item_id, str) or item_id not in CURE_ITEMS:
    raise ActionError("エラー", "このアイテムは使用できません。")
  if not isinstance(num, int) or num < 1:
    raise ActionError("エラー", "使用する数が正しくありません。")
  check_not_full(act)
  row = act.find("userItemList", item_id)
  if row is None or row["quantity"] < num:
    raise ActionError("エラー", "アイテムが足りません。")
  row["quantity"] -= num
  act.put("userItemList", row)
  add(act, CURE_ITEMS[item_id] * num)


def today_start() -> datetime:
  """Today 0:00 in Japan, when the daily Sakuradite count resets."""
  day = datetime.now(JAPAN)
  return day.replace(hour=0, minute=0, second=0, microsecond=0)


def spend_money(act: Action, cost: int) -> None:
  """Pay Sakuradite, the free kinds first (as the gacha does)."""
  # Imported here: gacha imports seed, which imports this module.
  from offline_server import gacha

  rows = [act.find("userItemList", i) for i in gacha.FREE_FIRST]
  if sum(r["quantity"] for r in rows if r) < cost:
    raise ActionError("エラー", "サクラダイトが足りません。")
  for row in rows:
    if row is None or cost == 0:
      continue
    used = min(row["quantity"], cost)
    if used:
      row["quantity"] -= used
      cost -= used
      act.put("userItemList", row)


@action("money/use")
def use_money(act: Action, body: Body) -> None:
  check_not_full(act)
  game_user = act.get("gameUser") or {}
  last = game_user.get("useMoneyDailyApCureAt")
  count: int = game_user.get("useMoneyDailyApCureCount") or 0
  if not last or parse(last) < today_start():
    count = 0
  if count >= MONEY_DAILY_LIMIT:
    raise ActionError("スタミナ回復", "本日はこれ以上回復できません。")
  spend_money(act, MONEY_COST)
  acp = status(act, "ACP")
  missing = status(act, "MAX_ACP")["point"] - acp["point"]
  add(act, max(missing, MONEY_REFILL_MIN))
  act.update(
    "gameUser",
    useMoneyDailyApCureCount=count + 1,
    useMoneyDailyApCureAt=now(),
  )
