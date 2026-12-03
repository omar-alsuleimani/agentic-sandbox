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

    def write_raw(self, text="old\n"):
        with open(self.path, "w", encoding="utf-8") as stream:
            stream.write(text)

    def test_save_replaces_a_temporary_file_and_fsyncs_first(self):
        self.write_raw()
        calls = []
        real_fsync, real_replace = os.fsync, os.replace
        with mock.patch("os.fsync", side_effect=lambda fd: (calls.append("fsync"), real_fsync(fd))[1]), \
                mock.patch("os.replace", side_effect=lambda a, b: (calls.append(("replace", a, b)), real_replace(a, b))[1]):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(calls[0], "fsync")
        kind, source, target = calls[1]
        self.assertEqual((kind, target), ("replace", os.path.realpath(self.path)))
        self.assertEqual(os.path.dirname(source), os.path.realpath(self.dir.name))
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def assert_failure_leaves_file(self, patch):
        self.write_raw()
        with open(self.path, "rb") as stream:
            before = stream.read()
        with patch, self.assertRaises(OSError):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_failure_while_writing(self):
        self.assert_failure_leaves_file(mock.patch("json.dump", side_effect=OSError("disk full")))

    def test_failure_in_fsync(self):
        self.assert_failure_leaves_file(mock.patch("os.fsync", side_effect=OSError("io")))

    def test_failure_in_replace(self):
        self.assert_failure_leaves_file(mock.patch("os.replace", side_effect=OSError("busy")))

    def test_failure_on_new_file_leaves_nothing(self):
        with mock.patch("os.replace", side_effect=OSError("busy")), self.assertRaises(OSError):
            store.save(Stock(), self.path)
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            self.write_raw()
            os.chmod(self.path, mode)
            store.save(Stock(), self.path)
            self.assertEqual(os.stat(self.path).st_mode & 0o777, mode)

    def test_new_file_follows_the_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
            plain = os.path.join(self.dir.name, "plain")
            with open(plain, "w"):
                pass
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, os.stat(plain).st_mode & 0o777)

    def test_save_through_a_symlink_updates_the_target(self):
        target_dir = os.path.join(self.dir.name, "real")
        os.mkdir(target_dir)
        target = os.path.join(target_dir, "stock.json")
        with open(target, "w", encoding="utf-8") as stream:
            stream.write("old\n")
        os.chmod(target, 0o640)
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(store.load(self.path).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(os.stat(target).st_mode & 0o777, 0o640)
        self.assertEqual(os.listdir(target_dir), ["stock.json"])
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["real", "stock.json"])


if __name__ == "__main__":
    unittest.main()
