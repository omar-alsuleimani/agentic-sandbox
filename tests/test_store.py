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
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch(f"stockroom.store.{target}", side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_fsyncs_before_replace(self):
        calls = []
        real_replace = os.replace
        with mock.patch("stockroom.store.os.fsync", side_effect=lambda fd: calls.append("fsync")), \
                mock.patch("stockroom.store.os.replace",
                           side_effect=lambda a, b: (calls.append("replace"), real_replace(a, b))):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_temp_file_is_in_the_directory_and_flushed_at_fsync(self):
        seen = {}
        real_replace = os.replace

        def fsync(fd):
            seen["files"] = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
            with open(os.path.join(self.dir.name, seen["files"][0]), "rb") as temp:
                seen["content"] = temp.read()

        def replace(src, dst):
            seen["src"] = src
            real_replace(src, dst)

        with mock.patch("stockroom.store.os.fsync", side_effect=fsync), \
                mock.patch("stockroom.store.os.replace", side_effect=replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(len(seen["files"]), 1)
        self.assertEqual(os.path.dirname(seen["src"]), self.dir.name)
        self.assertEqual(os.path.basename(seen["src"]), seen["files"][0])
        self.assertEqual(json.loads(seen["content"])["items"][0]["sku"], "A-1")
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), seen["content"])

    def _assert_saved_through(self, link, target):
        store.save(Stock([Item("A-1", "Anvil", 5)]), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])

    def test_save_follows_symlink(self):
        target = os.path.join(self.dir.name, "real.json")
        store.save(Stock(), target)
        os.chmod(target, 0o600)
        os.symlink(target, self.path)
        self._assert_saved_through(self.path, target)
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)

    def test_save_follows_chain_of_symlinks(self):
        target = os.path.join(self.dir.name, "real.json")
        store.save(Stock(), target)
        os.symlink("real.json", os.path.join(self.dir.name, "mid.json"))
        os.symlink("mid.json", self.path)
        self._assert_saved_through(self.path, target)

    def test_save_follows_relative_link_into_other_directory(self):
        other = os.path.join(self.dir.name, "other")
        os.mkdir(other)
        target = os.path.join(other, "real.json")
        os.symlink(os.path.join("other", "real.json"), self.path)
        self._assert_saved_through(self.path, target)
        self.assertEqual(sorted(os.listdir(other)), ["real.json"])
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["other", "stock.json"])

    def test_save_follows_dangling_symlink(self):
        target = os.path.join(self.dir.name, "new.json")
        os.symlink(target, self.path)
        self._assert_saved_through(self.path, target)

    def _assert_save_refused(self, path, error):
        victim = os.path.join(self.dir.name, "stock.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), victim)
        with open(victim, "rb") as stream:
            before = stream.read()
        with self.assertRaises(error):
            store.save(Stock(), path)
        with open(victim, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["stock.json"])

    def test_save_refuses_missing_component_before_dotdot(self):
        self._assert_save_refused(os.path.join(self.dir.name, "missing", "..", "stock.json"), FileNotFoundError)

    def test_save_refuses_non_directory_component_before_dotdot(self):
        with open(os.path.join(self.dir.name, "file"), "w"):
            pass
        victim = os.path.join(self.dir.name, "stock.json")
        store.save(Stock(), victim)
        with self.assertRaises(NotADirectoryError):
            store.save(Stock(), os.path.join(self.dir.name, "file", "..", "stock.json"))

    def test_save_refuses_symlink_target_with_missing_component_before_dotdot(self):
        link = os.path.join(self.dir.name, "link.json")
        os.symlink(os.path.join("missing", "..", "stock.json"), link)
        victim = os.path.join(self.dir.name, "stock.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), victim)
        with open(victim, "rb") as stream:
            before = stream.read()
        with self.assertRaises(FileNotFoundError):
            store.save(Stock(), link)
        with open(victim, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["link.json", "stock.json"])

    def test_save_refuses_symlink_loop(self):
        os.symlink("b.json", os.path.join(self.dir.name, "a.json"))
        os.symlink("a.json", os.path.join(self.dir.name, "b.json"))
        with self.assertRaises(OSError):
            store.save(Stock(), os.path.join(self.dir.name, "a.json"))
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["a.json", "b.json"])

    def test_save_follows_existing_dotdot_path(self):
        os.mkdir(os.path.join(self.dir.name, "sub"))
        store.save(Stock([Item("A-1", "Anvil", 5)]), os.path.join(self.dir.name, "sub", "..", "stock.json"))
        self.assertEqual(store.load(self.path).items(), [Item("A-1", "Anvil", 5)])

    def test_failed_save_through_symlink_keeps_target(self):
        target = os.path.join(self.dir.name, "real.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), target)
        os.symlink(target, self.path)
        with open(target, "rb") as stream:
            before = stream.read()
        with mock.patch("stockroom.store.os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock(), self.path)
        with open(target, "rb") as stream:
            self.assertEqual(stream.read(), before)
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
