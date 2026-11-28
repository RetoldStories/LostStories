"""The login bonus (docs/49-login-bonus.md): the weekly bonus and the total
bonus a player gets with the first menu page of a day.

Verified in the MyPage answer of 2026-11-16 (the only one with a bonus) and in
the gameUser of five later MyPage answers, unless marked:
  the first menu page of a Japan day is a login: loginDayCount and
    continuousLoginDayCount (while the last login was the day before, else 1)
    go up, lastLoginDate is today 0:00 and secondLastLoginDate the date before
  the weekly bonus is one table of seven days (a pattern of loginBonusList);
    loginBonusCount is the day paid today, loginBonusPattern the table, set at
    its first login (loginBonusPatternSetAt); a week runs Monday to Sunday
    (loginBonusPeriod "11/16〜11/22") and takes the next pattern
  the total bonus (loginBonusTotalList) pays a milestone when loginDayCount
    reaches its day; loginBonusTotalGetDay is the last one paid
  the answer carries loginBonusList, loginBonusTotalList and loginBonusPeriod
    only on the page that made the login (the client opens its popup for any
    such list that is present), and receivedLoginBonusTotalList when a
    milestone was paid
Your decisions (2026-11-28): the rewards go straight to the account, not into
the present box (nothing about this was captured); only days with a login
count; the week changes on Monday 0:00 Japan time. Guesses: the order of the
patterns after A2 (rules/login.toml), and that a new week starts at day 1.
Not built: the comeback, start dash, campaign, lottery and birthday bonuses.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from offline_server import gacha, rules
from offline_server.actions import Action
from offline_server.store import JAPAN
from offline_server.wire import Json


@dataclass
class LoginData:
  # pattern: its days in order
  weeks: dict[str, list[Json]]
  totals: list[Json]


DATA: LoginData | None = None


def configure(master: Path | None) -> None:
  """Load the bonus tables from the master lists; None turns the login bonus
  off."""
  global DATA
  if master is None:
    DATA = None
    return
  weeks: dict[str, list[Json]] = {}
  for row in rules.master_list(master, "loginBonusList"):
    weeks.setdefault(row["pattern"], []).append(row)
  if not weeks:
    DATA = None
    return
  DATA = LoginData(
    weeks={k: sorted(v, key=lambda r: r["day"]) for k, v in weeks.items()},
    totals=sorted(
      rules.master_list(master, "loginBonusTotalList"), key=lambda r: r["day"]
    ),
  )


def enabled() -> bool:
  return DATA is not None


def day_of(stamp: object) -> date | None:
  """The Japan date of a stored time, None for an empty or missing one."""
  if not isinstance(stamp, str) or not stamp:
    return None
  return datetime.fromisoformat(stamp).astimezone(JAPAN).date()


def next_pattern(current: object, known: list[str]) -> str | None:
  """The pattern after current in the rules' order (the first one if current
  is unknown), among the patterns the master list has."""
  order = [p for p in rules.current().login.patterns if p in known]
  if not order:
    return None
  if not isinstance(current, str) or current not in order:
    return order[0]
  return order[(order.index(current) + 1) % len(order)]


def period(monday: date) -> str:
  sunday = monday + timedelta(days=6)
  return f"{monday.month}/{monday.day}〜{sunday.month}/{sunday.day}"


def pay(act: Action, codes: str, at: str) -> None:
  for code in codes.split(","):
    gacha.give_reward(act, code, 1, at)


def process(act: Action, at: datetime | None = None) -> None:
  """The login of the account's first menu page of a day: counts it, pays
  today's rewards and puts the page fields of the popup into act.extra. Does
  nothing on later pages of the day."""
  game_user = act.get("gameUser")
  if DATA is None or game_user is None:
    return
  moment = (at or datetime.now(JAPAN)).astimezone(JAPAN)
  stamp = moment.isoformat()
  today = moment.date()
  last = day_of(game_user.get("lastLoginDate"))
  if last is not None and last >= today:
    return
  monday = today - timedelta(days=today.weekday())
  set_at = day_of(game_user.get("loginBonusPatternSetAt"))
  pattern = game_user.get("loginBonusPattern")
  count = (game_user.get("loginBonusCount") or 0) + 1
  new_week = set_at is None or set_at < monday or pattern not in DATA.weeks
  if new_week:
    pattern = next_pattern(pattern, list(DATA.weeks))
    count = 1
  if pattern is None:
    return
  days = DATA.weeks[pattern]
  today_row = next((r for r in days if r["day"] == count), None)
  if today_row is not None:
    pay(act, today_row["rewardCodes"], stamp)
  day_count = (game_user.get("loginDayCount") or 0) + 1
  paid_up_to = game_user.get("loginBonusTotalGetDay") or 0
  received = [r for r in DATA.totals if paid_up_to < r["day"] <= day_count]
  for row in received:
    pay(act, row["rewardCodes"], stamp)
  fields: Json = {
    "loginBonusPattern": pattern,
    "loginBonusCount": count,
    "loginBonusGetAt": stamp,
    "loginDayCount": day_count,
    "continuousLoginDayCount": (
      (game_user.get("continuousLoginDayCount") or 0) + 1
      if last == today - timedelta(days=1)
      else 1
    ),
    "secondLastLoginDate": game_user.get("lastLoginDate") or "",
    "lastLoginDate": moment.replace(
      hour=0, minute=0, second=0, microsecond=0
    ).isoformat(),
  }
  if new_week:
    fields["loginBonusPatternSetAt"] = stamp
  if received:
    fields["loginBonusTotalGetDay"] = received[-1]["day"]
    fields["loginBonusTotalGetAt"] = stamp
  act.update("gameUser", **fields)
  act.extra["loginBonusList"] = days
  act.extra["loginBonusTotalList"] = DATA.totals
  act.extra["loginBonusPeriod"] = period(monday)
  if received:
    act.extra["receivedLoginBonusTotalList"] = received
