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
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch(target, side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_fsyncs_complete_temp_file_in_same_directory_before_replace(self):
        calls = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            names = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
            self.assertEqual(len(names), 1)
            with open(os.path.join(self.dir.name, names[0]), "rb") as stream:
                calls.append(("fsync", stream.read()))
            real_fsync(fd)

        def replace(src, dst):
            calls.append(("replace", os.path.dirname(os.path.abspath(src))))
            real_replace(src, dst)

        with mock.patch("os.fsync", side_effect=fsync), mock.patch("os.replace", side_effect=replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual([c[0] for c in calls], ["fsync", "replace"])
        with open(self.path, "rb") as stream:
            self.assertEqual(calls[0][1], stream.read())
        self.assertEqual(calls[1][1], os.path.realpath(self.dir.name))

    def test_failure_after_partial_write_keeps_file(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()

        def partial(data, stream, **kwargs):
            stream.write('{"version": 1, "it')
            stream.flush()
            raise OSError("disk full")

        with mock.patch("json.dump", side_effect=partial):
            with self.assertRaises(OSError):
                store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_temp_file_is_private_while_written(self):
        store.save(Stock(), self.path)
        os.chmod(self.path, 0o600)
        modes = []
        real_fchmod = os.fchmod
        old = os.umask(0o022)
        try:
            with mock.patch("os.fchmod", side_effect=lambda fd, m: (modes.append(os.fstat(fd).st_mode & 0o077),
                                                                    real_fchmod(fd, m))):
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        finally:
            os.umask(old)
        self.assertEqual(modes, [0])

    def test_long_stock_filename(self):
        path = os.path.join(self.dir.name, "x" * 255)
        store.save(Stock(), path)
        self.assertEqual(len(store.load(path)), 0)

    def test_fdopen_failure_closes_descriptor(self):
        opened = []
        real_open = os.open

        def tracking_open(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd

        with mock.patch("os.open", side_effect=tracking_open), \
                mock.patch("os.fdopen", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock(), self.path)
        with self.assertRaises(OSError):
            os.fstat(opened[0])
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(os.stat(self.path).st_mode & 0o777, mode)

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o640)

    def test_umask_is_not_touched(self):
        with mock.patch("os.umask", side_effect=AssertionError("umask used")):
            store.save(Stock(), self.path)
        self.assertEqual(len(store.load(self.path)), 0)

    def test_save_through_symlink_updates_target(self):
        target_dir = tempfile.TemporaryDirectory()
        self.addCleanup(target_dir.cleanup)
        target = os.path.join(target_dir.name, "real.json")
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(len(store.load(target)), 1)
        self.assertEqual(os.stat(target).st_mode & 0o777, 0o640)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])
        self.assertEqual(os.listdir(target_dir.name), ["real.json"])

    def test_save_through_dangling_symlink_creates_target(self):
        target = os.path.join(self.dir.name, "real.json")
        link = os.path.join(self.dir.name, "link.json")
        os.symlink(target, link)
        store.save(Stock([Item("A-1", "Anvil", 5)]), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(len(store.load(target)), 1)


if __name__ == "__main__":
    unittest.main()
