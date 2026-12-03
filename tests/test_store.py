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

    def test_failed_save_keeps_file_and_leaves_no_temporary(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        with mock.patch("os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_failure_while_writing_is_cleaned_up(self):
        with mock.patch("os.fsync", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(os.listdir(self.dir.name), [])

    def test_fsync_before_replace(self):
        calls = []
        real_fsync, real_replace = os.fsync, os.replace
        with mock.patch("os.fsync", side_effect=lambda fd: (calls.append("fsync"), real_fsync(fd))[1]), \
                mock.patch("os.replace", side_effect=lambda a, b: (calls.append("replace"), real_replace(a, b))[1]):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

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

    def _saved_content(self, path):
        store.save(Stock([Item("A-1", "Anvil", 5)]), path)

    def test_save_through_symlink_updates_target(self):
        other = os.path.join(self.dir.name, "other")
        os.mkdir(other)
        target = os.path.join(other, "real.json")
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        link = os.path.join(self.dir.name, "link.json")
        os.symlink(target, link)
        self._saved_content(link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o640)
        self.assertEqual(os.listdir(other), ["real.json"])

    def test_save_through_chain_of_relative_symlinks(self):
        os.mkdir(os.path.join(self.dir.name, "a"))
        os.mkdir(os.path.join(self.dir.name, "b"))
        target = os.path.join(self.dir.name, "b", "real.json")
        store.save(Stock(), target)
        inner = os.path.join(self.dir.name, "a", "l1")
        os.symlink(os.path.join("..", "b", "real.json"), inner)
        os.symlink(os.path.join("a", "l1"), self.path)
        self._saved_content(self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertTrue(os.path.islink(inner))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])

    def test_save_through_dangling_symlink_creates_target(self):
        target = os.path.join(self.dir.name, "new.json")
        os.symlink("new.json", self.path)
        self._saved_content(self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])

    def test_paths_the_file_system_rejects_still_fail(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        name = os.path.basename(self.path)
        os.symlink(name, os.path.join(self.dir.name, "link"))
        for bad in (self.path + "/", self.path + "/child", self.dir.name + "/missing/../" + name,
                    self.path + "/../" + name, self.dir.name + "/link/", self.dir.name + "/link/../" + name):
            with self.subTest(path=bad):
                with self.assertRaises(OSError):
                    store.save(Stock(), bad)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(sorted(os.listdir(self.dir.name)), ["link", name])

    def test_symlink_loop_fails(self):
        os.symlink("loop", os.path.join(self.dir.name, "loop"))
        with self.assertRaises(OSError):
            store.save(Stock(), os.path.join(self.dir.name, "loop"))
        self.assertEqual(os.listdir(self.dir.name), ["loop"])

    def _replace_source_dir(self, path):
        sources = []
        real_replace = os.replace

        def replace(src, dst):
            sources.append(os.path.dirname(os.path.realpath(src)))
            real_replace(src, dst)

        with mock.patch("os.replace", side_effect=replace):
            store.save(Stock(), path)
        return sources

    def test_temporary_file_is_in_the_stock_file_directory(self):
        sub = os.path.join(self.dir.name, "sub")
        os.mkdir(sub)
        other = os.path.join(self.dir.name, "other")
        os.mkdir(other)
        os.symlink(os.path.join(other, "real.json"), os.path.join(sub, "link.json"))
        cases = [(self.path, self.dir.name),
                 (os.path.join(sub, "stock.json"), sub),
                 (os.path.join(sub, "link.json"), other)]
        for path, expected in cases:
            with self.subTest(path=path):
                self.assertEqual(self._replace_source_dir(path), [os.path.realpath(expected)])
        old = os.getcwd()
        os.chdir(sub)
        try:
            self.assertEqual(self._replace_source_dir("rel.json"), [os.path.realpath(sub)])
        finally:
            os.chdir(old)

    def test_content_is_flushed_before_fsync(self):
        for items in ([], [Item("A-1", "Anvil", 5)], [Item(f"S-{n}", "Ü" * 50, n) for n in range(500)]):
            with self.subTest(items=len(items)):
                seen = []
                real_fsync = os.fsync

                def fsync(fd):
                    for name in os.listdir(self.dir.name):
                        if name != "stock.json":
                            with open(os.path.join(self.dir.name, name), encoding="utf-8") as stream:
                                seen.append(stream.read())
                    real_fsync(fd)

                with mock.patch("os.fsync", side_effect=fsync):
                    store.save(Stock(items), self.path)
                with open(self.path, encoding="utf-8") as stream:
                    final = stream.read()
                self.assertEqual(seen, [final])


if __name__ == "__main__":
    unittest.main()
