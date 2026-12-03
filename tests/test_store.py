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

    def _stock(self):
        return Stock([Item("A-1", "Anvil", 5)])

    def test_save_fsyncs_and_replaces(self):
        with mock.patch("os.fsync", wraps=os.fsync) as fsync, \
                mock.patch("os.replace", wraps=os.replace) as replace:
            store.save(self._stock(), self.path)
        fsync.assert_called_once()
        self.assertEqual(replace.call_args[0][1], self.path)
        self.assertEqual(os.path.dirname(replace.call_args[0][0]), self.dir.name)

    def test_content_is_flushed_and_fsynced_before_replace(self):
        events = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            events.append(("fsync", os.pread(fd, os.fstat(fd).st_size, 0)))
            real_fsync(fd)

        def replace(src, dst):
            with open(src, "rb") as stream:
                events.append(("replace", stream.read()))
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(self._stock(), self.path)
        self.assertEqual([event[0] for event in events], ["fsync", "replace"])
        with open(self.path, "rb") as stream:
            final = stream.read()
        self.assertTrue(final.endswith(b"}\n"))
        self.assertEqual(events[0][1], final)  # fully flushed when fsynced
        self.assertEqual(events[1][1], final)

    def test_fsync_receives_the_temporary_file(self):
        seen = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            seen.append(os.fstat(fd).st_ino)
            real_fsync(fd)

        def replace(src, dst):
            seen.append(os.stat(src).st_ino)
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(self._stock(), self.path)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(os.stat(self.path).st_ino, seen[0])

    def test_save_through_symlink_updates_target(self):
        target = os.path.join(self.dir.name, "real.json")
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        os.symlink(target, self.path)
        store.save(self._stock(), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(os.stat(target).st_mode & 0o7777, 0o640)
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["real.json", "stock.json"])

    def test_failed_save_keeps_file_and_leaves_no_temp(self):
        store.save(self._stock(), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch(target, side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_existing_permissions_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=mode):
                store.save(self._stock(), self.path)
                os.chmod(self.path, mode)
                store.save(self._stock(), self.path)
                self.assertEqual(os.stat(self.path).st_mode & 0o7777, mode)

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(self._stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o7777, 0o640)


if __name__ == "__main__":
    unittest.main()
