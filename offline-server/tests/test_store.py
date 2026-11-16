"""Tests for the file store (store.py): one JSON file per account.

Standard library only: hatch run python -m unittest discover tests
"""

import json
import tempfile
import time
import unittest
from pathlib import Path

from offline_server.store import Store


class StoreTest(unittest.TestCase):
  def setUp(self) -> None:
    self.tmp = tempfile.TemporaryDirectory()
    self.folder = Path(self.tmp.name) / "accounts"
    self.store = Store(self.folder)
    self.user = self.store.create_user(viewer_id="1")
    self.sns: str = self.user["snsUserId"]

  def tearDown(self) -> None:
    self.tmp.cleanup()

  def test_one_readable_file_per_account(self) -> None:
    self.store.save_changes(
      self.sns,
      {"gameUser": {"name": "a"}},
      {"userItemList": {"GOLD": {"itemId": "GOLD", "quantity": 5}}},
      {},
    )
    account = json.loads((self.folder / f"{self.sns}.json").read_text("utf-8"))
    self.assertEqual(account["objects"]["gameUser"], {"name": "a"})
    self.assertEqual(
      account["rows"]["userItemList"]["GOLD"], {"itemId": "GOLD", "quantity": 5}
    )
    self.assertEqual(account["viewerId"], "1")

  def test_rows_keep_their_order_and_deletions_work(self) -> None:
    rows = {str(i): {"itemId": i} for i in (3, 1, 2)}
    self.store.save_changes(self.sns, {}, {"userItemList": rows}, {})
    self.store.save_changes(
      self.sns, {}, {"userItemList": {"1": {"itemId": 1, "n": 9}}}, {}
    )
    self.store.save_changes(self.sns, {}, {}, {"userItemList": ["3"]})
    self.assertEqual(
      self.store.load_rows(self.sns, "userItemList"),
      [{"itemId": 1, "n": 9}, {"itemId": 2}],
    )

  def test_a_file_edited_by_hand_is_read_again(self) -> None:
    self.assertEqual(self.store.load_rows(self.sns, "userItemList"), [])
    path = self.folder / f"{self.sns}.json"
    account = json.loads(path.read_text("utf-8"))
    account["rows"]["userItemList"] = {"GOLD": {"itemId": "GOLD"}}
    time.sleep(0.01)  # a new modification time
    path.write_text(json.dumps(account), encoding="utf-8")
    self.assertEqual(
      self.store.load_rows(self.sns, "userItemList"), [{"itemId": "GOLD"}]
    )

  def test_reads_are_copies(self) -> None:
    self.store.save_changes(
      self.sns, {}, {"userItemList": {"A": {"itemId": "A", "x": {"n": 1}}}}, {}
    )
    self.store.load_rows(self.sns, "userItemList")[0]["x"]["n"] = 2
    self.assertEqual(
      self.store.load_rows(self.sns, "userItemList")[0]["x"], {"n": 1}
    )

  def test_ids_that_could_leave_the_folder_are_unknown(self) -> None:
    for bad in ("../x", r"..\x", "a/b", "", "a.json", "x" * 65):
      self.assertIsNone(self.store.find_user(bad), bad)
    self.assertEqual(
      sorted(p.name for p in self.folder.iterdir()), [f"{self.sns}.json"]
    )

  def test_delete_account(self) -> None:
    self.store.delete_account(self.sns)
    self.assertIsNone(self.store.find_user(self.sns))
    self.assertEqual(list(self.folder.iterdir()), [])


if __name__ == "__main__":
  unittest.main()
