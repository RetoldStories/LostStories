"""Tests for the game rules (rules.py) and the database's changes on top of
them (database.py): the shipped defaults, partial changes, broken files, the
pilot and KMF changes, reading again after an edit.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from loguru import logger

from offline_server import rules
from offline_server.database import FileDatabase

CARDS = [
  {"cardId": 101, "hp": 1000, "cost": 7, "name": "a", "rarity": {"x": 1}},
  {"cardId": 103048, "hp": 1000},  # Kallen, in the shipped bonus_kmfs
]
PARTS = [
  {
    "knightmareFrameCustomizeId": 5001,
    "knightmareFrameId": 2820,
    "cost": 5,
    "speed": 1.5,
  }
]
KMFS = [{"knightmareFrameId": 2820}, {"knightmareFrameId": 30}]


class RulesTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    root = Path(self.tmp.name)
    self.defaults = root / "defaults"
    shutil.copytree(rules.FOLDER, self.defaults)
    self.master = root / "master"
    self.master.mkdir()
    (self.master / "cardList.json").write_text(json.dumps(CARDS))
    (self.master / "knightmareFrameCustomizeList.json").write_text(
      json.dumps(PARTS)
    )
    (self.master / "knightmareFrameList.json").write_text(json.dumps(KMFS))
    self.db = FileDatabase(root / "data")
    self.listeners = list(rules.STATE.listeners)

  def tearDown(self) -> None:
    rules.STATE.listeners[:] = self.listeners
    rules.configure(rules.FOLDER)
    self.tmp.cleanup()

  def write(self, path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    # A later modification time, however coarse the file system's clock.
    stat = path.stat()
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))

  def change(self, name: str, text: str) -> None:
    self.write(self.db.folder / name, text)

  def read(self) -> rules.Rules:
    return rules.read(self.defaults, self.db, self.master)

  def broken(self) -> str:
    with self.assertRaises(ValueError) as caught:
      self.read()
    return str(caught.exception)

  def test_shipped_defaults_load(self) -> None:
    r = rules.read(rules.FOLDER)
    self.assertEqual(r.stamina.money_daily_limit, 30)
    self.assertEqual(
      r.gacha.rates.guaranteed.cards, {"CARD_4": 30, "CARD_3": 970}
    )
    self.assertEqual(r.gacha.house_banners[0].rate_up, [103048])
    self.assertEqual(r.fixed_user.rank, 20)
    self.assertEqual((r.pilots, r.kmfs), ({}, {}))

  def test_an_empty_database_means_the_defaults(self) -> None:
    self.assertEqual(self.read(), rules.read(rules.FOLDER))

  def test_a_change_names_only_the_values_it_changes(self) -> None:
    self.change("rules/stamina.toml", "money_daily_limit = 50\n")
    self.change("rules/training.toml", "odds = { GOOD = 60, GREAT = 35 }\n")
    self.change("rules/fixed-user.toml", "[items]\nGACHA_TICKET = 5\n")
    r = self.read()
    self.assertEqual(
      (r.stamina.money_daily_limit, r.stamina.money_cost), (50, 100)
    )
    self.assertEqual(r.training.odds, {"GOOD": 60, "GREAT": 35, "EXCELLENT": 5})
    self.assertEqual(r.fixed_user.items["GACHA_TICKET"], 5)
    self.assertEqual(r.fixed_user.items["SKIP_TRAINING"], 10)

  def test_a_list_is_replaced_whole(self) -> None:
    self.change(
      "rules/gacha.toml",
      "[[house_banners]]\nid = 9002\ntemplate = 1001\nrate_up = []\n"
      'description = "x"\n',
    )
    banners = self.read().gacha.house_banners
    self.assertEqual([(b.id, b.exchange) for b in banners], [(9002, [])])

  def test_unknown_key_in_a_change_is_rejected(self) -> None:
    self.change("rules/stamina.toml", "refill_speed = 2\n")
    error = self.broken()
    self.assertIn("with ", error)
    self.assertIn("stamina.toml: refill_speed", error)

  def test_unknown_rules_file_is_rejected(self) -> None:
    self.change("rules/weather.toml", "rain = 2\n")
    self.assertIn("weather.toml: no such rules", self.broken())

  def test_missing_default_is_rejected(self) -> None:
    self.write(self.defaults / "training.toml", "odds = { GOOD = 100 }\n")
    self.assertIn("training.toml: multipliers", self.broken())

  def test_rates_must_add_up_to_1000(self) -> None:
    self.change("rules/gacha.toml", "[rates.guaranteed.cards]\nCARD_3 = 900\n")
    self.assertIn("add up to 930", self.broken())

  def test_pilot_and_kmf_changes_are_applied(self) -> None:
    self.change("pilots/101.toml", "hp = 1200\n")
    self.change("kmfs/5001.toml", "speed = 2\n")
    rules.configure(self.defaults, self.master, self.db)
    card = rules.master_list(self.master, "cardList")[0]
    self.assertEqual((card["hp"], card["cost"]), (1200, 7))
    part = rules.master_list(self.master, "knightmareFrameCustomizeList")[0]
    self.assertEqual(part["speed"], 2)

  def test_bad_pilot_changes_are_rejected(self) -> None:
    self.change(
      "pilots/101.toml", 'hp = "many"\nluck = 1\nrarity = 2\ncardId = 102\n'
    )
    self.change("pilots/999.toml", "hp = 1\n")
    error = self.broken()
    for problem in (
      "101.toml: hp: str where the game has int",
      "101.toml: luck: no such field",
      "101.toml: rarity: cannot be changed",
      "101.toml: cardId: cannot be changed",
      "999.toml: no such cardId",
    ):
      self.assertIn(problem, error)

  def test_bad_bonus_kmfs_are_rejected(self) -> None:
    self.change("rules/gacha.toml", "[bonus_kmfs]\n999 = 2820\n101 = 7\n")
    error = self.broken()
    self.assertIn("bonus_kmfs.999: no such cardId", error)
    self.assertIn("bonus_kmfs.101: no such knightmareFrameId 7", error)
    self.change("rules/gacha.toml", "[bonus_kmfs]\n101 = 30\n")
    self.assertIn("bonus_kmfs.101: KMF 30 has no parts", self.broken())

  def test_a_nested_value_in_a_pilot_change_is_rejected(self) -> None:
    self.change("pilots/101.toml", "[rarity]\nx = 2\n")
    self.assertIn("101.toml: rarity", self.broken())

  def test_an_entry_file_must_be_named_by_its_id(self) -> None:
    self.change("pilots/kallen.toml", "hp = 1\n")
    self.assertIn("kallen.toml: the file name must be the id", self.broken())

  def test_a_change_equal_to_the_game_is_noted(self) -> None:
    self.change("pilots/101.toml", "hp = 1000\n")
    notes: list[str] = []
    sink = logger.add(lambda m: notes.append(str(m)), level="WARNING")
    try:
      rules.configure(self.defaults, self.master, self.db)
    finally:
      logger.remove(sink)
    self.assertIn("pilots 101: hp changes nothing", "".join(notes))

  def test_an_edit_is_read_again_and_a_broken_one_ignored(self) -> None:
    rules.configure(self.defaults, self.master, self.db)
    calls: list[int] = []
    rules.on_change(lambda: calls.append(rules.current().stamina.money_cost))
    self.change("rules/stamina.toml", "money_cost = 50\n")
    rules.refresh()
    self.assertEqual(calls, [50])
    self.change("rules/stamina.toml", "money_cost = \n")
    errors: list[str] = []
    sink = logger.add(lambda m: errors.append(str(m)), level="ERROR")
    try:
      rules.refresh()
    finally:
      logger.remove(sink)
    self.assertIn("rules not changed", "".join(errors))
    self.assertEqual(rules.current().stamina.money_cost, 50)
    self.assertEqual(calls, [50])


if __name__ == "__main__":
  unittest.main()
