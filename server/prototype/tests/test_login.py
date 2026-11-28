"""Tests for the login bonus (login.py): when a menu page is a login, the
weekly tables and the total milestones.

Standard library only: hatch run python -m unittest discover tests
"""

import tempfile
import unittest
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

from offline_server import actions, login
from offline_server.login import LoginData
from offline_server.store import JAPAN, Store
from offline_server.wire import Json

MONDAY = datetime(2026, 11, 23, 9, 0, tzinfo=JAPAN)


def week(pattern: str, item: str) -> list[Json]:
  return [
    {"pattern": pattern, "day": d, "rewardCodes": f"ITEM_{item}_{d}"}
    for d in range(1, 8)
  ]


class LoginTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)
    self.saved = login.DATA
    login.DATA = LoginData(
      weeks={"A1": week("A1", "GOLD"), "A2": week("A2", "EXP")},
      totals=[
        {"day": 3, "rewardCodes": "ITEM_PRESENTED_MONEY_100"},
        {"day": 5, "rewardCodes": "ITEM_PRESENTED_MONEY_200,ITEM_SKIP_QUEST_1"},
      ],
    )
    yesterday = MONDAY - timedelta(days=1)
    actions.apply(
      self.store,
      self.user,
      lambda act: act.set(
        "gameUser",
        {
          "lastLoginDate": yesterday.isoformat(),
          "loginDayCount": 0,
          "continuousLoginDayCount": 0,
        },
      ),
    )

  def tearDown(self) -> None:
    login.DATA = self.saved
    self.tmp.cleanup()

  def visit(self, at: datetime) -> Json:
    return actions.apply(self.store, self.user, partial(login.process, at=at))

  def game_user(self) -> Json:
    obj = self.store.load_object(self.user["snsUserId"], "gameUser")
    assert obj is not None
    return obj

  def items(self) -> dict[str, int]:
    return {
      r["itemId"]: r["quantity"]
      for r in self.store.load_rows(self.user["snsUserId"], "userItemList")
    }

  def test_the_first_page_of_a_day_pays_and_a_later_one_does_not(self) -> None:
    page = self.visit(MONDAY)
    self.assertEqual(self.items(), {"GOLD": 1})
    self.assertEqual(page["loginBonusPeriod"], "11/23〜11/29")
    self.assertEqual(
      [r["day"] for r in page["loginBonusList"]], list(range(1, 8))
    )
    self.assertNotIn("receivedLoginBonusTotalList", page)
    user = self.game_user()
    self.assertEqual(
      (
        user["loginBonusPattern"],
        user["loginBonusCount"],
        user["loginDayCount"],
      ),
      ("A1", 1, 1),
    )
    self.assertEqual(user["lastLoginDate"], "2026-11-23T00:00:00+09:00")
    self.assertEqual(self.visit(MONDAY + timedelta(hours=5)), {})
    self.assertEqual(self.items(), {"GOLD": 1})

  def test_only_days_with_a_login_count(self) -> None:
    self.visit(MONDAY)
    self.visit(MONDAY + timedelta(days=1))
    user = self.game_user()
    self.assertEqual(
      (user["loginBonusCount"], user["continuousLoginDayCount"]), (2, 2)
    )
    self.assertEqual(user["secondLastLoginDate"], "2026-11-23T00:00:00+09:00")
    # Wednesday is skipped: the next login pays day 3 and the streak restarts.
    self.visit(MONDAY + timedelta(days=3))
    user = self.game_user()
    self.assertEqual(
      (
        user["loginBonusCount"],
        user["continuousLoginDayCount"],
        user["loginDayCount"],
      ),
      (3, 1, 3),
    )
    self.assertEqual(self.items()["GOLD"], 1 + 2 + 3)

  def test_a_new_week_takes_the_next_pattern_from_day_one(self) -> None:
    self.visit(MONDAY + timedelta(days=5))
    sunday = MONDAY + timedelta(days=6)
    self.visit(sunday)
    self.assertEqual(self.game_user()["loginBonusCount"], 2)
    page = self.visit(sunday + timedelta(days=1))
    user = self.game_user()
    self.assertEqual(
      (user["loginBonusPattern"], user["loginBonusCount"]), ("A2", 1)
    )
    self.assertEqual(user["loginBonusPatternSetAt"][:10], "2026-11-30")
    self.assertEqual(page["loginBonusPeriod"], "11/30〜12/6")
    self.assertEqual(page["loginBonusList"][0]["pattern"], "A2")
    # After the last pattern the order starts again.
    self.visit(sunday + timedelta(days=8))
    self.assertEqual(self.game_user()["loginBonusPattern"], "A1")

  def test_a_milestone_is_paid_once_when_its_day_is_reached(self) -> None:
    self.visit(MONDAY)
    self.visit(MONDAY + timedelta(days=1))
    page = self.visit(MONDAY + timedelta(days=2))
    self.assertEqual(
      [r["day"] for r in page["receivedLoginBonusTotalList"]], [3]
    )
    self.assertEqual(self.items()["PRESENTED_MONEY"], 100)
    user = self.game_user()
    self.assertEqual(user["loginBonusTotalGetDay"], 3)
    page = self.visit(MONDAY + timedelta(days=3))
    self.assertNotIn("receivedLoginBonusTotalList", page)
    page = self.visit(MONDAY + timedelta(days=4))
    self.assertEqual(self.items()["PRESENTED_MONEY"], 300)
    self.assertEqual(self.items()["SKIP_QUEST"], 1)
    self.assertEqual(self.game_user()["loginBonusTotalGetDay"], 5)


if __name__ == "__main__":
  unittest.main()
