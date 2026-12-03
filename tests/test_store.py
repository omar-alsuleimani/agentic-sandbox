import json
import os
import stat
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

    def read_bytes(self):
        with open(self.path, "rb") as stream:
            return stream.read()

    def test_save_fsyncs_before_replace_in_same_directory(self):
        calls = []
        real_fsync, real_replace = os.fsync, os.replace
        with mock.patch("os.fsync", side_effect=lambda fd: (calls.append("fsync"), real_fsync(fd))[1]), \
                mock.patch("os.replace", side_effect=lambda a, b: (calls.append(("replace", a)), real_replace(a, b))[1]):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(calls[0], "fsync")
        self.assertEqual(calls[1][0], "replace")
        self.assertTrue(os.path.samefile(os.path.dirname(calls[1][1]), self.dir.name))

    def assert_failure_leaves_file(self, patch):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        before = self.read_bytes()
        with patch, self.assertRaises(OSError):
            store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
        self.assertEqual(self.read_bytes(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_failed_fsync_keeps_file_and_leaves_no_temp(self):
        self.assert_failure_leaves_file(mock.patch("os.fsync", side_effect=OSError("disk")))

    def test_failed_replace_keeps_file_and_leaves_no_temp(self):
        self.assert_failure_leaves_file(mock.patch("os.replace", side_effect=OSError("busy")))

    def test_failed_write_keeps_file_and_leaves_no_temp(self):
        self.assert_failure_leaves_file(mock.patch("json.dump", side_effect=OSError("full")))

    def test_failed_save_of_new_file_leaves_nothing(self):
        with mock.patch("os.replace", side_effect=OSError("busy")), self.assertRaises(OSError):
            store.save(Stock(), self.path)
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), mode)

    def test_temporary_file_is_never_more_open_than_existing_file(self):
        store.save(Stock(), self.path)
        os.chmod(self.path, 0o600)
        modes = []
        real_dump = json.dump

        def spy(obj, stream, *args, **kwargs):
            modes.append(stat.S_IMODE(os.fstat(stream.fileno()).st_mode))
            return real_dump(obj, stream, *args, **kwargs)

        old = os.umask(0o022)
        try:
            with mock.patch("json.dump", side_effect=spy):
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        finally:
            os.umask(old)
        self.assertEqual(modes, [0o600])

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)

    def test_save_through_symlink_updates_target(self):
        target = os.path.join(self.dir.name, "shared", "stock.json")
        os.mkdir(os.path.dirname(target))
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o640)
        self.assertEqual(sorted(os.listdir(os.path.dirname(target))), ["stock.json"])

    def test_save_through_dangling_symlink_creates_target(self):
        target = os.path.join(self.dir.name, "target.json")
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])


if __name__ == "__main__":
    unittest.main()
