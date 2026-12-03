import json
import os
import pathlib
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

    def _stock(self):
        return Stock([Item("A-1", "Anvil", 5)])

    def test_save_order_content_and_temp_location(self):
        events = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            # What a reader of the file sees at this point: everything flushed.
            temps = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
            self.assertEqual(len(temps), 1)
            with open(os.path.join(self.dir.name, temps[0]), "rb") as stream:
                events.append(("fsync", stream.read()))
            real_fsync(fd)

        def replace(src, dst):
            with open(src, "rb") as stream:
                events.append(("replace", os.path.dirname(os.path.abspath(src)), stream.read()))
            real_replace(src, dst)

        for make in (str, os.fsencode, pathlib.Path):
            with self.subTest(make=make):
                events.clear()
                with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
                    store.save(self._stock(), make(self.path))
                with open(self.path, "rb") as stream:
                    final = stream.read()
                self.assertEqual([e[0] for e in events], ["fsync", "replace"])
                self.assertEqual(events[0][1], final)
                self.assertEqual(os.path.realpath(os.fsdecode(events[1][1])), os.path.realpath(self.dir.name))
                self.assertEqual(events[1][2], final)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_bytes_and_pathlike_paths(self):
        for make in (os.fsencode, pathlib.Path):
            with self.subTest(make=make):
                store.save(self._stock(), make(self.path))
                self.assertEqual(store.load(self.path).items(), self._stock().items())
                os.remove(self.path)

    def test_relative_path(self):
        old = os.getcwd()
        os.chdir(self.dir.name)
        self.addCleanup(os.chdir, old)
        store.save(self._stock(), "stock.json")
        self.assertEqual(os.listdir("."), ["stock.json"])

    def test_symlinks_are_followed(self):
        real_dir = os.path.join(self.dir.name, "real")
        os.mkdir(real_dir)
        target = os.path.join(real_dir, "stock.json")
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        links = {
            "absolute": (os.path.join(self.dir.name, "abs.json"), target),
            "relative": (os.path.join(self.dir.name, "rel.json"), os.path.join("real", "stock.json")),
        }
        os.symlink(os.path.join(self.dir.name, "abs.json"), os.path.join(self.dir.name, "chain.json"))
        links["chain"] = (os.path.join(self.dir.name, "chain.json"), target)
        os.symlink(target, links["absolute"][0])
        os.symlink(links["relative"][1], links["relative"][0])
        for name, (link, _) in links.items():
            with self.subTest(name):
                store.save(self._stock(), link)
                self.assertTrue(os.path.islink(link))
                self.assertEqual(store.load(target).items(), self._stock().items())
                self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o640)
                store.save(Stock(), target)

    def test_dangling_symlink_creates_target(self):
        target = os.path.join(self.dir.name, "new.json")
        link = os.path.join(self.dir.name, "link.json")
        os.symlink("new.json", link)
        store.save(self._stock(), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(store.load(target).items(), self._stock().items())

    def test_failure_leaves_file_untouched_and_no_temp(self):
        store.save(self._stock(), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target), mock.patch(target, side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    store.save(Stock(), self.path)
            with open(self.path, "rb") as stream:
                self.assertEqual(stream.read(), before)
            self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=mode):
                store.save(self._stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock(), self.path)
                self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), mode)

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(self._stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o640)


if __name__ == "__main__":
    unittest.main()
