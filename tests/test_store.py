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

    def test_failed_save_keeps_file_and_leaves_no_temp(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.fsync", "os.replace"):
            with mock.patch(target, side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
            with open(self.path, "rb") as stream:
                self.assertEqual(stream.read(), before)
            self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_flushes_and_fsyncs_before_replacing(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        events = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            temps = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
            self.assertEqual(len(temps), 1)
            with open(os.path.join(self.dir.name, temps[0]), "rb") as stream:
                events.append(("fsync", stream.read()))
            real_fsync(fd)

        def replace(src, dst):
            self.assertEqual(os.path.dirname(os.path.abspath(src)), os.path.realpath(self.dir.name))
            with open(self.path, "rb") as stream:
                self.assertEqual(stream.read(), before)
            with open(src, "rb") as stream:
                events.append(("replace", stream.read()))
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        with open(self.path, "rb") as stream:
            after = stream.read()
        self.assertNotEqual(after, before)
        self.assertEqual(events, [("fsync", after), ("replace", after)])

    def test_fdopen_failure_closes_descriptor_and_leaves_no_temp(self):
        opened = []
        real_open = os.open

        def tracking_open(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd

        with mock.patch("os.open", tracking_open), mock.patch("os.fdopen", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock(), self.path)
        self.assertEqual(len(opened), 1)
        with self.assertRaises(OSError):
            os.fstat(opened[0])
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_symbolic_link_is_kept_and_target_replaced(self):
        target_dir = os.path.join(self.dir.name, "real")
        os.mkdir(target_dir)
        target = os.path.join(target_dir, "stock.json")
        link = os.path.join(self.dir.name, "link.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), target)
        os.symlink(target, link)
        store.save(Stock([Item("B-2", "Bolt", 1)]), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(store.load(target).items(), [Item("B-2", "Bolt", 1)])
        self.assertEqual(os.listdir(target_dir), ["stock.json"])
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["link.json", "real"])

    def test_existing_permissions_kept(self):
        for mode in (0o600, 0o640):
            with open(self.path, "w") as stream:
                stream.write("{}")
            os.chmod(self.path, mode)
            store.save(Stock(), self.path)
            self.assertEqual(os.stat(self.path).st_mode & 0o777, mode)

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o640)

    def test_long_filename(self):
        path = os.path.join(self.dir.name, "x" * 250)
        store.save(Stock([Item("A-1", "Anvil", 5)]), path)
        store.save(Stock([Item("B-2", "Bolt", 1)]), path)
        self.assertEqual(store.load(path).items(), [Item("B-2", "Bolt", 1)])
        self.assertEqual(os.listdir(self.dir.name), ["x" * 250])

    def test_bytes_path(self):
        path = os.fsencode(self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), path)
        self.assertEqual(store.load(path).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])


if __name__ == "__main__":
    unittest.main()
