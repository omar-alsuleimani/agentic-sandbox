import json
import os
import tempfile
import unittest
from unittest import mock

from stockroom import Item, Stock, store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "stock.json")

    def test_missing_file_is_an_empty_stock(self):
        self.assertEqual(len(store.load(self.path)), 0)

    def test_round_trip(self):
        store.save(Stock([Item("A-1", "Anvil", 5), Item("Ü-2", "Überzug", 1)]), self.path)
        self.assertEqual(store.load(self.path).items(), [Item("A-1", "Anvil", 5), Item("Ü-2", "Überzug", 1)])

    def test_unknown_version_is_refused(self):
        with open(self.path, "w", encoding="utf-8") as stream:
            json.dump({"version": 99, "items": []}, stream)
        with self.assertRaises(ValueError):
            store.load(self.path)

    def test_failed_save_keeps_the_file_and_leaves_no_temporary_file(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch(f"stockroom.store.{target}", side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_failed_first_save_leaves_nothing(self):
        with mock.patch("stockroom.store.os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_content_is_synced_before_it_is_put_in_place(self):
        calls = []
        with mock.patch("stockroom.store.os.fsync", side_effect=lambda fd: calls.append("fsync")), \
                mock.patch("stockroom.store.os.replace", side_effect=lambda a, b: calls.append("replace")):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(os.stat(self.path).st_mode & 0o7777, mode)

    def test_new_file_follows_the_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o7777, 0o640)


if __name__ == "__main__":
    unittest.main()
