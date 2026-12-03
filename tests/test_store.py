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
        self.dir_name = os.path.realpath(self.dir.name)
        self.path = os.path.join(self.dir_name, "stock.json")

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
        for target in ("os.replace", "os.fsync"):
            with mock.patch(target, side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
            with open(self.path, "rb") as stream:
                self.assertEqual(stream.read(), before)
            self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_unserialisable_stock_fails_cleanly(self):
        with self.assertRaises(TypeError):
            store.save(Stock([Item("A-1", object(), 1)]), self.path)
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_save_fsyncs_and_replaces(self):
        with mock.patch("os.fsync", wraps=os.fsync) as fsync, \
                mock.patch("os.replace", wraps=os.replace) as replace:
            store.save(Stock(), self.path)
        fsync.assert_called_once()
        self.assertEqual(replace.call_args[0][1], self.path)
        self.assertEqual(os.path.dirname(replace.call_args[0][0]), self.dir.name)

    def test_fsync_follows_flush_and_precedes_replace(self):
        events = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            temps = [n for n in os.listdir(self.dir_name) if n.endswith(".tmp")]
            with open(os.path.join(self.dir_name, temps[0]), encoding="utf-8") as stream:
                events.append(("fsync", json.load(stream)))  # complete content already written
            real_fsync(fd)

        def replace(src, dst):
            events.append(("replace", None))
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual([name for name, _ in events], ["fsync", "replace"])
        self.assertEqual(events[0][1]["items"][0]["sku"], "A-1")

    def test_symlinks_are_followed_not_replaced(self):
        other = os.path.join(self.dir_name, "elsewhere")
        os.mkdir(other)
        target = os.path.join(other, "real.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), target)
        os.chmod(target, 0o600)
        mid = os.path.join(self.dir_name, "mid.json")
        os.symlink(target, mid)
        cases = {"direct": target, "chain": mid, "relative": os.path.join("elsewhere", "real.json")}
        for label, link_to in cases.items():
            with self.subTest(label):
                if os.path.lexists(self.path):
                    os.unlink(self.path)
                os.symlink(link_to, self.path)
                store.save(Stock([Item(label, "N", 1)]), self.path)
                self.assertTrue(os.path.islink(self.path))
                self.assertEqual(store.load(target).items(), [Item(label, "N", 1)])
                self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)
                self.assertEqual(sorted(os.listdir(other)), ["real.json"])

    def test_dangling_symlink_creates_its_target(self):
        target = os.path.join(self.dir_name, "new.json")
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with open(self.path, "w") as stream:
                stream.write("{}")
            os.chmod(self.path, mode)
            store.save(Stock(), self.path)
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
