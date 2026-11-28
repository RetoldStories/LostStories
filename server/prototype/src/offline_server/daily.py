"""Daily quests (docs/47-battles.md): the daily clear limit, extra clears and
the weekday bonus.

A daily quest is fought like any battle (battles.py); what is special is the
limit per daily type. Verified in the captures of 2026-11-24 to 28 and in the
client (js/quest/DailyQuestTop.js) unless marked:
  the tiers of a type (510 and 511 are GOLD_CARD_EXP, 512 and 513 are
    CARD_REVISION_BISHOP_STAR, ...) share a limit of maxClearCount (3) clears
    a day; userDailyQuestList has one row per type with dailyClearCount,
    dailyAdditionalCount, recentClearedAt (and recentAdditionalAt)
  a win counts one clear, answered as the changed row (battle/end)
  the client counts a row only if recentClearedAt or recentAdditionalAt is
    today in Japan, so the limit resets at 0:00 Japan time
  money/increase/dailyquest {dailyType} adds one clear for 25 Sakuradite, up
    to maxAdditionalCount a day (the client's numbers; the server's charge
    was never captured)
  on one weekday per type (dayOfWeekCoefficientMap) every drop pays double
    (your statement, and 511 on a Saturday: 2 per drop against 1 listed)
Guesses: a skipped battle counts like a win, a loss counts nothing, a run
over the limit is refused with the real server's "unexpected error" body.
"""

from datetime import date, datetime

from offline_server import quests, rules, stamina
from offline_server.actions import VIEWS, Action, ActionError, action
from offline_server.store import JAPAN, now
from offline_server.wire import Body, Json, as_json

MODEL = "userDailyQuestList"
# datetime.weekday(): Monday is 0.
WEEKDAYS = (
  "MONDAY",
  "TUESDAY",
  "WEDNESDAY",
  "THURSDAY",
  "FRIDAY",
  "SATURDAY",
  "SUNDAY",
)


def day_types() -> dict[str, Json]:
  """The daily types by name, as the daily quests carry them."""
  return {
    q["dailyType"]["name"]: q["dailyType"]
    for q in quests.data().quests.values()
    if q["questType"] == "DAILY"
  }


def is_daily(quest: Json) -> bool:
  return quest["questType"] == "DAILY"


def today() -> date:
  return datetime.now(JAPAN).date()


def is_today(stamp: object) -> bool:
  return (
    isinstance(stamp, str)
    and datetime.fromisoformat(stamp).astimezone(JAPAN).date() == today()
  )


def counts(row: Json | None) -> tuple[int, int]:
  """(clears, extra clears) of today; a row that was last changed on an
  earlier day counts nothing."""
  if row is None or not (
    is_today(row.get("recentClearedAt"))
    or is_today(row.get("recentAdditionalAt"))
  ):
    return 0, 0
  return row.get("dailyClearCount") or 0, row.get("dailyAdditionalCount") or 0


def changed(act: Action, type_name: str, clears: int, extra: int) -> Json:
  """The type's row with today's counts raised, stale counts dropped (the
  client reads the counts as they are as soon as one date is today)."""
  row = act.find(MODEL, type_name) or {
    "dailyTypeName": type_name,
    "createdAt": now(),
  }
  was_clears, was_extra = counts(row)
  row.update(
    dailyClearCount=was_clears + clears,
    dailyAdditionalCount=was_extra + extra,
  )
  if clears:
    row["recentClearedAt"] = now()
  if extra:
    row["recentAdditionalAt"] = now()
  return row


def check(act: Action, quest: Json) -> None:
  """Refuse a daily quest whose type has no clear left today."""
  if not is_daily(quest):
    return
  daily_type = quest["dailyType"]
  clears, extra = counts(act.find(MODEL, daily_type["name"]))
  if clears >= daily_type["maxClearCount"] + extra:
    raise ActionError("予期せぬエラー", "予期せぬエラーが発生しました。")


def count_clear(act: Action, quest: Json) -> None:
  if is_daily(quest):
    act.put(MODEL, changed(act, quest["dailyType"]["name"], 1, 0))


def coefficient(quest: Json) -> float:
  """What every drop is multiplied by today: the bonus day of the type."""
  if not is_daily(quest):
    return 1.0
  by_day: Json = quest["dailyType"].get("dayOfWeekCoefficientMap") or {}
  return float(by_day.get(WEEKDAYS[datetime.now(JAPAN).weekday()], 1))


def row_view(row: Json) -> Json | None:
  """The row as the client gets it, with its type object first; None (left
  out) for a type no quest carries."""
  daily_type = day_types().get(row["dailyTypeName"])
  return None if daily_type is None else {"dailyType": daily_type, **row}


VIEWS[MODEL] = row_view


@action("money/increase/dailyquest")
def increase(act: Action, body: Body) -> None:
  """One more clear today for a daily type."""
  name = as_json(body).get("dailyType")
  daily_type = day_types().get(name) if isinstance(name, str) else None
  if daily_type is None:
    raise ActionError("エラー", "このクエストは増やせません。")
  _, extra = counts(act.find(MODEL, daily_type["name"]))
  if extra >= daily_type["maxAdditionalCount"]:
    raise ActionError("エラー", "本日のクリア可能増加数が上限に達しています。")
  stamina.spend_money(act, rules.current().battle.daily_increase_cost)
  act.put(MODEL, changed(act, daily_type["name"], 0, 1))
