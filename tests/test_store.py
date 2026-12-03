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
        with mock.patch("os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
        with open(self.path, "rb") as stream:
            self.assertEqual(stream.read(), before)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_fsyncs_before_replace(self):
        calls = []
        real_fsync, real_replace = os.fsync, os.replace
        with mock.patch("os.fsync", side_effect=lambda fd: (calls.append("fsync"), real_fsync(fd))[1]), \
                mock.patch("os.replace", side_effect=lambda a, b: (calls.append("replace"), real_replace(a, b))[1]):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_content_is_flushed_when_fsynced_and_temp_is_beside_stock_file(self):
        seen = {}
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            # Read through another descriptor: only flushed bytes are visible.
            for name in os.listdir(self.dir.name):
                with open(os.path.join(self.dir.name, name), "rb") as stream:
                    seen.setdefault("content", stream.read())
            real_fsync(fd)

        def replace(src, dst):
            seen["src"], seen["dst"] = src, dst
            real_replace(src, dst)

        with mock.patch("os.fsync", side_effect=fsync), mock.patch("os.replace", side_effect=replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertIn(b'"A-1"', seen["content"])
        self.assertEqual(os.path.dirname(seen["src"]), self.dir.name)
        self.assertEqual(seen["dst"], self.path)
        self.assertNotEqual(seen["src"], seen["dst"])

    def test_long_file_names_can_be_saved(self):
        for length in (100, 240, 250, 255):
            with self.subTest(length=length):
                path = os.path.join(self.dir.name, "s" * (length - 5) + ".json")
                store.save(Stock([Item("A-1", "Anvil", 5)]), path)
                self.assertEqual(len(store.load(path)), 1)
        path = os.path.join(self.dir.name, "ü" * 127)  # 254 bytes
        store.save(Stock(), path)
        self.assertTrue(os.path.exists(path))

    def test_saving_through_symlinks_updates_the_target(self):
        sub = os.path.join(self.dir.name, "sub")
        os.mkdir(sub)
        cases = {}
        real = os.path.join(sub, "real.json")
        store.save(Stock([Item("O-1", "Old", 1)]), real)
        cases["existing"] = (os.path.join(self.dir.name, "l1.json"), real)
        cases["dangling"] = (os.path.join(self.dir.name, "l2.json"), os.path.join(sub, "new.json"))
        cases["relative chain"] = (os.path.join(self.dir.name, "l3.json"), None)
        os.symlink(real, cases["existing"][0])
        os.symlink(cases["dangling"][1], cases["dangling"][0])
        os.symlink(os.path.join("sub", "l4.json"), cases["relative chain"][0])
        os.symlink("new2.json", os.path.join(sub, "l4.json"))
        cases["relative chain"] = (cases["relative chain"][0], os.path.join(sub, "new2.json"))
        for name, (link, target) in cases.items():
            with self.subTest(name):
                store.save(Stock([Item("A-1", "Anvil", 5)]), link)
                self.assertTrue(os.path.islink(link))
                self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
        self.assertEqual(sorted(n for n in os.listdir(sub) if n.endswith(".tmp")), [])

    def test_invalid_path_components_still_raise(self):
        root = self.dir.name
        with open(os.path.join(root, "regular"), "w") as stream:
            stream.write("x")
        os.mkdir(os.path.join(root, "sub"))
        bad = {
            "missing": (os.path.join(root, "missing", "..", "out"), FileNotFoundError),
            "regular": (os.path.join(root, "regular", "..", "out"), NotADirectoryError),
            "missing deeper": (os.path.join(root, "missing", "a", "..", "..", "out"), FileNotFoundError),
        }
        for name, (path, error) in list(bad.items()):
            # the same invalid path reached as the target of a link
            link = os.path.join(root, "link-" + name.replace(" ", "-"))
            os.symlink(path, link)
            bad[name + " via link"] = (link, error)
        for name, (path, error) in bad.items():
            with self.subTest(name):
                with self.assertRaises(error):
                    store.save(Stock(), path)
        self.assertEqual(sorted(os.listdir(root)), sorted(
            ["regular", "sub"] + [n for n in os.listdir(root) if n.startswith("link-")]))
        self.assertFalse(os.path.exists(os.path.join(root, "out")))

    def test_valid_dot_dot_paths_work(self):
        os.mkdir(os.path.join(self.dir.name, "sub"))
        path = os.path.join(self.dir.name, "sub", "..", "out.json")
        store.save(Stock([Item("A-1", "Anvil", 5)]), path)
        self.assertEqual(len(store.load(os.path.join(self.dir.name, "out.json"))), 1)

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=mode):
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


if __name__ == "__main__":
    unittest.main()
