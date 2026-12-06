"""Tests for the profile's pilots (profile.py).

Standard library only: hatch run python -m unittest discover tests
"""

import tempfile
import unittest
from pathlib import Path

from offline_server import actions, profile, training
from offline_server.actions import Action, ActionError
from offline_server.store import Store
from offline_server.wire import Json

CARDS: dict[int, Json] = {
  1: {"cardId": 1, "charaId": 5, "name": "first"},
  2: {"cardId": 2, "charaId": 6, "name": "second"},
}


class ProfileTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    training.DATA = training.TrainingData(
      rooms={},
      exp={},
      growth={},
      cards=CARDS,
      items={
        "Bgm_A": {"itemId": "Bgm_A", "itemType": "BGM"},
        "MONEY": {"itemId": "MONEY", "itemType": "MONEY"},
      },
    )
    self.store = Store(Path(self.tmp.name) / "accounts")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

    def fill(act: Action) -> None:
      act.set(
        "gameUser",
        {"favoriteUserCardId": "A", "myPageCardId": 1, "myPageCard": CARDS[1]},
      )
      act.put("userCardList", {"userCardId": "A", "cardId": 1})
      act.put("userCardList", {"userCardId": "B", "cardId": 2})
      act.put("userEmblemList", {"emblemId": 7})
      act.put("userBackgroundGroupList", {"backgroundGroupId": 3})
      act.put(
        "userKnightmareFrameCustomizeList",
        {
          "userKnightmareFrameCustomizeId": "P",
          "knightmareFrameCustomizeId": 90,
        },
      )

    actions.apply(self.store, self.user, fill)

  def tearDown(self) -> None:
    training.DATA = None
    self.tmp.cleanup()

  def run_action(self, name: str, user_card_id: str) -> Json:
    return actions.run(
      self.store,
      name,
      self.user["snsUserId"],
      {"userCardId": user_card_id},
    )

  def game_user(self) -> Json:
    return self.store.load_object(self.user["snsUserId"], "gameUser") or {}

  def test_the_favorite_pilot_is_a_user_card(self) -> None:
    self.assertIs(
      actions.HANDLERS["gameUser/set/favorite"], profile.set_favorite
    )
    answer = self.run_action("gameUser/set/favorite", "B")
    self.assertEqual(answer["gameUser"]["favoriteUserCardId"], "B")
    self.assertEqual(self.game_user()["favoriteUserCardId"], "B")

  def test_the_menu_pilot_is_its_card_id_and_master_card(self) -> None:
    answer = self.run_action("gameUser/set/mypage", "B")
    self.assertEqual(answer["gameUser"]["myPageCardId"], 2)
    self.assertEqual(self.game_user()["myPageCard"], CARDS[2])

  def test_a_pilot_the_account_lacks_changes_nothing(self) -> None:
    for name in ("gameUser/set/favorite", "gameUser/set/mypage"):
      with self.assertRaises(ActionError):
        self.run_action(name, "NOBODY")
    self.assertEqual(self.game_user()["favoriteUserCardId"], "A")
    self.assertEqual(self.game_user()["myPageCardId"], 1)

  def call(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def refused(self, name: str, body: Json) -> None:
    before = self.game_user()
    with self.assertRaises(ActionError):
      self.call(name, body)
    self.assertEqual(self.game_user(), before)

  def test_name_comment_and_sex_keep_the_games_limits(self) -> None:
    self.call("gameUser/set/name", {"name": "ルルーシュ"})
    self.call("gameUser/set/comment", {"comment": ""})
    self.call("gameUser/set/sex", {"sex": "FEMALE"})
    self.assertEqual(
      (self.game_user()["name"], self.game_user()["sex"]),
      ("ルルーシュ", "FEMALE"),
    )
    for name, body in (
      ("set/name", {"name": ""}),
      ("set/name", {"name": "123456789"}),
      ("set/name", {"name": 5}),
      ("set/comment", {"comment": "x" * 61}),
      ("set/sex", {"sex": "OTHER"}),
    ):
      self.refused(f"gameUser/{name}", body)

  def test_the_birthday_comes_as_text_and_allows_29_february(self) -> None:
    answer = self.call(
      "gameUser/set/birthDay", {"birthMonth": "2", "birthDay": "29"}
    )
    self.assertEqual(
      (answer["gameUser"]["birthMonth"], answer["gameUser"]["birthDay"]),
      (2, 29),
    )
    for body in (
      {"birthMonth": "4", "birthDay": "31"},
      {"birthMonth": "13", "birthDay": "1"},
      {"birthMonth": "-", "birthDay": "-"},
      {},
    ):
      self.refused("gameUser/set/birthDay", body)
    self.assertEqual(self.game_user()["birthMonth"], 2)

  def test_emblem_and_background_must_be_the_accounts(self) -> None:
    self.call("gameUser/set/emblem", {"emblemId": 7})
    self.call("gameUser/set/display", {"backgroundGroupId": 3})
    self.assertEqual(
      (self.game_user()["emblemId"], self.game_user()["backgroundGroupId"]),
      (7, 3),
    )
    self.refused("gameUser/set/emblem", {"emblemId": 8})
    self.refused("gameUser/set/display", {"backgroundGroupId": 4})

  def test_one_bgm_is_set_and_unset_per_call(self) -> None:
    self.call("gameUser/set/bgm", {"bossBgmItemId": "Bgm_A"})
    self.assertEqual(self.game_user()["bossBgmItemId"], "Bgm_A")
    self.call("gameUser/unset/bgm", {"unsetBossBgm": True})
    self.assertIsNone(self.game_user()["bossBgmItemId"])
    for name, body in (
      ("set/bgm", {"bossBgmItemId": "MONEY"}),
      ("set/bgm", {"bossBgmItemId": "Nope"}),
      ("set/bgm", {"homeBgmItemId": "Bgm_A", "bossBgmItemId": "Bgm_A"}),
      ("set/bgm", {"unknownBgmItemId": "Bgm_A"}),
      ("unset/bgm", {}),
    ):
      self.refused(f"gameUser/{name}", body)

  def test_the_home_kmfs_follow_the_slots_sent(self) -> None:
    answer = self.call(
      "gameUser/save/homeKnightmareFrameCustomize",
      {"homeUserKnightmareFrameCustomizeId2": "P"},
    )["gameUser"]
    self.assertEqual(answer["homeUserKnightmareFrameCustomizeId2"], "P")
    self.assertEqual(answer["homeKnightmareFrameCustomizeId2"], 90)
    self.assertEqual(answer["homeUserKnightmareFrameCustomizeId1"], "")
    self.assertEqual(answer["homeKnightmareFrameCustomizeId1"], 0)
    self.refused(
      "gameUser/save/homeKnightmareFrameCustomize",
      {"homeUserKnightmareFrameCustomizeId1": "NOT-MINE"},
    )
    emptied = self.call("gameUser/save/homeKnightmareFrameCustomize", {})
    self.assertEqual(
      emptied["gameUser"]["homeUserKnightmareFrameCustomizeId2"], ""
    )

  def test_the_flags_are_set(self) -> None:
    self.call("gameUser/read/announcement", {})
    self.assertTrue(self.game_user()["announcementViewAt"])
    self.call("gameUser/review/accept", {})
    self.assertEqual(self.game_user()["userReviewStatus"], "ACCEPTED")
    for name in ("gameUser/review/reject", "gameUser/initialize"):
      self.assertNotIn(name, actions.HANDLERS)


if __name__ == "__main__":
  unittest.main()
