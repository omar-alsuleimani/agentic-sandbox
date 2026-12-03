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

    def test_long_stock_filename_can_be_saved(self):
        path = os.path.join(self.dir.name, "s" * 235 + ".json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), path)
        self.assertEqual(os.listdir(self.dir.name), [os.path.basename(path)])
        self.assertEqual(store.load(path).items(), Stock([Item("A-1", "Anvil", 5)]).items())

    def test_fsync_before_replace(self):
        calls = []
        real_replace = os.replace
        with mock.patch("os.fsync", side_effect=lambda fd: calls.append("fsync")):
            with mock.patch("os.replace", side_effect=lambda a, b: (calls.append("replace"), real_replace(a, b))):
                store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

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

    def _original(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            return stream.read()

    def _assert_untouched(self, before):
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_failure_while_writing_keeps_file_and_leaves_no_temp(self):
        before = self._original()
        with mock.patch("json.dump", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        self._assert_untouched(before)

    def test_partial_write_keeps_file_and_leaves_no_temp(self):
        before = self._original()

        def partial(data, stream, **kwargs):
            stream.write('{"version": 1, "it')
            stream.flush()
            raise OSError("disk full")

        with mock.patch("json.dump", side_effect=partial):
            with self.assertRaises(OSError):
                store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        self._assert_untouched(before)

    def test_temp_file_is_flushed_and_beside_stock_file_at_fsync(self):
        self._original()
        seen = []
        real_fsync = os.fsync

        def inspect(fd):
            temps = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
            seen.append(temps)
            with open(os.path.join(self.dir.name, temps[0]), "rb") as stream:
                seen.append(stream.read())
            real_fsync(fd)

        with mock.patch("os.fsync", side_effect=inspect):
            store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        self.assertEqual(len(seen[0]), 1)
        with open(self.path, "rb") as stream:
            self.assertEqual(seen[1], stream.read())
        self.assertIn(b"B-2", seen[1])

    def test_temp_file_is_never_broader_than_existing_file(self):
        with open(self.path, "w") as stream:
            stream.write("{}")
        os.chmod(self.path, 0o600)
        requested = []
        real_open = os.open

        def spy_open(p, flags, mode=0o777, **kw):
            requested.append(mode)
            return real_open(p, flags, mode, **kw)

        old = os.umask(0)
        try:
            with mock.patch("os.open", side_effect=spy_open):
                store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(requested, [0o600])
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_symbolic_link_is_kept_and_target_updated(self):
        target_dir = os.path.join(self.dir.name, "real")
        os.mkdir(target_dir)
        target = os.path.join(target_dir, "stock.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), target)
        os.chmod(target, 0o640)
        link = os.path.join(self.dir.name, "link.json")
        os.symlink(target, link)
        store.save(Stock([Item("B-2", "Bolt", 1)]), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(store.load(target).items(), [Item("B-2", "Bolt", 1)])
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o640)
        self.assertEqual(os.listdir(target_dir), ["stock.json"])
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["link.json", "real"])

    def test_fdopen_failure_closes_descriptor_and_leaves_no_temp(self):
        before = self._original()
        opened = []
        real_open = os.open

        def spy_open(*args, **kw):
            fd = real_open(*args, **kw)
            opened.append(fd)
            return fd

        with mock.patch("os.open", side_effect=spy_open), \
                mock.patch("os.fdopen", side_effect=OSError("no streams")):
            with self.assertRaises(OSError):
                store.save(Stock(), self.path)
        with self.assertRaises(OSError):
            os.fstat(opened[0])
        self._assert_untouched(before)


if __name__ == "__main__":
    unittest.main()
