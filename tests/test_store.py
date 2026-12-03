import json
import os
import tempfile
import stat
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

    def test_failed_save_keeps_file_and_leaves_no_temp(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch("stockroom.store." + target, side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_fsync_before_replace(self):
        calls = []
        with mock.patch("stockroom.store.os.fsync", side_effect=lambda fd: calls.append("fsync")), \
                mock.patch("stockroom.store.os.replace", side_effect=lambda a, b: calls.append("replace")):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_content_is_flushed_before_fsync(self):
        seen = []

        def fake_fsync(fd):
            # the descriptor is write-only, so read the temporary file by name
            for name in os.listdir(self.dir.name):
                if name.endswith(".tmp"):
                    with open(os.path.join(self.dir.name, name), "rb") as reader:
                        seen.append(reader.read())

        with mock.patch("stockroom.store.os.fsync", side_effect=fake_fsync):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            self.assertEqual(seen, [stream.read()])
        self.assertIn(b"Anvil", seen[0])

    @unittest.skipUnless(hasattr(os, "symlink"), "needs symlinks")
    def test_save_through_symlink_updates_target(self):
        target = os.path.join(self.dir.name, "real.json")
        store.save(Stock(), target)
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["real.json", "stock.json"])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), mode)

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)


if __name__ == "__main__":
    unittest.main()
