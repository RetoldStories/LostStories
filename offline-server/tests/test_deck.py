"""Tests for deck formation (deck.py): saving decks and names.

Standard library only: hatch run python -m unittest discover tests
"""

import tempfile
import unittest
from pathlib import Path

from offline_server import actions, deck, server
from offline_server.actions import Action
from offline_server.store import Store
from offline_server.wire import Json


class DeckTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.store = Store(Path(self.tmp.name) / "test.sqlite3")
    self.user = self.store.create_user(viewer_id="1", tutorial_id=None)

    def fill(act: Action) -> None:
      for i in (1, 2, 3):
        act.put("userCardList", {"userCardId": f"c{i}", "cardId": i})
        act.put("userKnightmareFrameList", {"userKnightmareFrameId": f"k{i}"})
      act.put("userStatusList", {"statusId": "MAX_DECK", "point": 2})
      act.put(
        "userDeckList",
        {
          "deckType": "MAIN1",
          "createdAt": "then",
          "name": "A",
          "userCardId3": "x",
        },
      )

    actions.apply(self.store, self.user, fill)

  def tearDown(self) -> None:
    self.store.db.close()
    self.tmp.cleanup()

  def run_action(self, name: str, body: Json) -> Json:
    return actions.run(self.store, name, self.user["snsUserId"], body)

  def deck(self, deck_type: str) -> Json:
    rows = self.store.load_rows(self.user["snsUserId"], "userDeckList")
    return next(r for r in rows if r["deckType"] == deck_type)

  def test_registered_by_the_server(self) -> None:
    self.assertIn(deck, server.ACTION_MODULES)
    for name in ("deck/save", "deck/saveList", "deck/set/name"):
      self.assertTrue(actions.known(name), name)

  def test_save_replaces_the_slots_and_keeps_the_rest(self) -> None:
    answer = self.run_action(
      "deck/save",
      {
        "deckType": "MAIN1",
        "userCardIdList": ["c2", "c1"],
        "userKnightmareFrameIdList": ["k1", "k2"],
      },
    )
    row = answer["userDeckList"][0]
    self.assertEqual(
      row,
      {
        "deckType": "MAIN1",
        "createdAt": "then",
        "name": "A",
        "userCardId1": "c2",
        "userKnightmareFrameId1": "k1",
        "userCardId2": "c1",
        "userKnightmareFrameId2": "k2",
      },
    )  # the old third slot is gone, empty slots are left out

  def test_save_list_and_a_new_deck(self) -> None:
    self.run_action(
      "deck/saveList",
      {
        "userDeckInfoList": [
          {
            "deckType": "MAIN1",
            "userCardIdList": [],
            "userKnightmareFrameIdList": [],
          },
          {
            "deckType": "MAIN2",
            "userCardIdList": ["c3"],
            "userKnightmareFrameIdList": ["k3"],
          },
        ]
      },
    )
    self.assertNotIn("userCardId1", self.deck("MAIN1"))
    self.assertEqual(self.deck("MAIN2")["userCardId1"], "c3")

  def test_refusals_change_nothing(self) -> None:
    bad: list[Json] = [
      {
        "deckType": "MAIN16",
        "userCardIdList": [],
        "userKnightmareFrameIdList": [],
      },
      {
        "deckType": "MAIN1",
        "userCardIdList": ["c1"],
        "userKnightmareFrameIdList": [],
      },
      {
        "deckType": "MAIN1",
        "userCardIdList": ["c1", "c1"],
        "userKnightmareFrameIdList": ["k1", "k2"],
      },
      {
        "deckType": "MAIN1",
        "userCardIdList": ["zz"],
        "userKnightmareFrameIdList": ["k1"],
      },
      {
        "deckType": "MAIN1",
        "userCardIdList": ["c1", "c2", "c3"],
        "userKnightmareFrameIdList": ["k1", "k2", "k3"],
      },
    ]
    for body in bad:
      with self.assertRaises(actions.ActionError, msg=body):
        self.run_action("deck/save", body)
    self.assertEqual(self.deck("MAIN1")["userCardId3"], "x")

  def test_name(self) -> None:
    answer = self.run_action(
      "deck/set/name", {"deckType": "MAIN2", "name": "黒の騎士団"}
    )
    self.assertEqual(answer["userDeckList"][0]["name"], "黒の騎士団")
    with self.assertRaises(actions.ActionError):
      self.run_action("deck/set/name", {"deckType": "MAIN2", "name": "x" * 11})


if __name__ == "__main__":
  unittest.main()
