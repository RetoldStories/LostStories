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
      rooms={}, exp={}, growth={}, cards=CARDS, items={}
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


if __name__ == "__main__":
  unittest.main()
