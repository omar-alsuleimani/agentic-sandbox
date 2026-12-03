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

    def _read(self):
        with open(self.path, "rb") as stream:
            return stream.read()

    def test_failed_save_keeps_file_and_leaves_no_temp(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        before = self._read()
        for target in ("os.fsync", "os.replace", "json.dump"):
            with self.subTest(target):
                with mock.patch(f"stockroom.store.{target}", side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 9)]), self.path)
                self.assertEqual(self._read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_fsyncs_before_replace(self):
        calls = []
        with mock.patch("stockroom.store.os.fsync", side_effect=lambda fd: calls.append("fsync")), \
                mock.patch("stockroom.store.os.replace", side_effect=lambda a, b: calls.append("replace")):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_content_is_flushed_to_a_temp_file_in_the_same_directory_before_fsync(self):
        directory = os.path.realpath(self.dir.name)
        seen = {}

        def fsync(fd):
            names = [n for n in os.listdir(directory) if n != "stock.json"]
            seen["names"] = names
            with open(os.path.join(directory, names[0]), "rb") as stream:
                seen["content"] = stream.read()

        def replace(src, dst):
            seen["src_dir"] = os.path.dirname(os.path.realpath(src))
            seen["dst"] = dst

        with mock.patch("stockroom.store.os.fsync", side_effect=fsync), \
                mock.patch("stockroom.store.os.replace", side_effect=replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual(len(seen["names"]), 1)
        self.assertEqual(json.loads(seen["content"])["items"][0]["sku"], "A-1")
        self.assertEqual(seen["src_dir"], directory)
        self.assertEqual(seen["dst"], os.path.join(directory, "stock.json"))

    def test_save_through_symlinks_updates_the_target(self):
        real_dir = os.path.join(self.dir.name, "real")
        os.mkdir(real_dir)
        target = os.path.join(real_dir, "stock.json")
        store.save(Stock(), target)
        os.chmod(target, 0o640)
        direct = os.path.join(self.dir.name, "direct.json")
        chain_mid = os.path.join(self.dir.name, "mid.json")
        chain = os.path.join(self.dir.name, "chain.json")
        os.symlink(target, direct)
        os.symlink("real/stock.json", chain_mid)  # relative link
        os.symlink("mid.json", chain)  # link to a link
        for link in (direct, chain_mid, chain):
            with self.subTest(link=os.path.basename(link)):
                store.save(Stock([Item("A-1", "Anvil", 5)]), link)
                self.assertTrue(os.path.islink(link))
                self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
                self.assertEqual(os.stat(target).st_mode & 0o777, 0o640)
                store.save(Stock(), target)
        self.assertEqual(os.listdir(real_dir), ["stock.json"])

    def test_save_through_dangling_symlink_creates_the_target(self):
        target = os.path.join(self.dir.name, "later.json")
        os.symlink(target, self.path)
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])

    def test_temp_file_is_private_while_content_is_written(self):
        for mode in (0o600, 0o400, 0o666, 0o644):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                modes = []
                real_dump = json.dump

                def dump(*args, **kwargs):
                    temps = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
                    modes.extend(os.stat(os.path.join(self.dir.name, n)).st_mode & 0o777 for n in temps)
                    return real_dump(*args, **kwargs)

                with mock.patch("stockroom.store.json.dump", side_effect=dump):
                    store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(modes, [0o600])
                self.assertEqual(os.stat(self.path).st_mode & 0o7777, mode)

    def test_existing_permissions_are_kept(self):
        for mode in (0o600, 0o640, 0o4755, 0o2755, 0o6750, 0o4700):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                if os.stat(self.path).st_mode & 0o7777 != mode:
                    self.skipTest(f"this system does not let us set mode {oct(mode)}")
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(os.stat(self.path).st_mode & 0o7777, mode)

    def test_existing_mode_is_applied_after_the_content_is_written(self):
        # Writing clears setuid and setgid, so the mode has to be applied once the content is out.
        for mode in (0o6750, 0o4755, 0o2755, 0o640):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                events = []
                real_stat = os.stat

                def fake_stat(p, *a, **k):
                    result = real_stat(p, *a, **k)
                    if p == os.path.realpath(self.path):
                        values = list(result)
                        values[0] = (result.st_mode & ~0o7777) | mode
                        result = os.stat_result(values)
                    return result

                with mock.patch("stockroom.store.os.stat", side_effect=fake_stat), \
                        mock.patch("stockroom.store.os.fchmod", side_effect=lambda fd, m: events.append(("chmod", m))), \
                        mock.patch("stockroom.store.os.fsync", side_effect=lambda fd: events.append(("fsync",))), \
                        mock.patch("stockroom.store.json.dump", side_effect=lambda *a, **k: events.append(("dump",))):
                    store.save(Stock(), self.path)
                self.assertEqual(events, [("dump",), ("chmod", mode), ("fsync",)])

    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o640)


if __name__ == "__main__":
    unittest.main()
