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

    def test_save_fsyncs_and_replaces(self):
        with mock.patch("os.fsync", wraps=os.fsync) as fsync, mock.patch("os.replace", wraps=os.replace) as replace:
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        fsync.assert_called_once()
        src, dst = replace.call_args[0]
        self.assertEqual(os.path.dirname(src), os.path.dirname(self.path))
        self.assertEqual(dst, self.path)
        self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_content_is_flushed_and_fsynced_before_replace(self):
        events = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            # What a reader of the temporary file sees at this moment, without any further flush.
            (temp,) = os.listdir(self.dir.name)
            with open(os.path.join(self.dir.name, temp), "rb") as stream:
                events.append(("fsync", stream.read()))
            real_fsync(fd)

        def replace(src, dst):
            events.append(("replace", None))
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        self.assertEqual([name for name, _ in events], ["fsync", "replace"])
        with open(self.path, "rb") as stream:
            self.assertEqual(events[0][1], stream.read())

    def test_saving_through_links_updates_the_target(self):
        os.mkdir(os.path.join(self.dir.name, "real"))
        os.mkdir(os.path.join(self.dir.name, "other"))
        target = os.path.join(self.dir.name, "real", "stock.json")
        links = {
            "absolute": (os.path.join(self.dir.name, "abs.json"), target),
            "relative": (os.path.join(self.dir.name, "rel.json"), os.path.join("real", "stock.json")),
            "chain": (os.path.join(self.dir.name, "other", "chain.json"), os.path.join("..", "rel.json")),
        }
        for kind, (link, destination) in links.items():
            os.symlink(destination, link)
        for existing in (False, True):
            for kind, (link, _) in links.items():
                with self.subTest(kind=kind, existing=existing):
                    if existing:
                        os.chmod(target, 0o640)
                    store.save(Stock([Item(kind, "Thing", int(existing))]), link)
                    self.assertTrue(os.path.islink(link))
                    self.assertEqual(store.load(target).items(), [Item(kind, "Thing", int(existing))])
                    if existing:
                        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o640)
            self.assertEqual(sorted(os.listdir(os.path.join(self.dir.name, "real"))), ["stock.json"])

    def test_saving_through_a_dangling_link_creates_the_target(self):
        target = os.path.join(self.dir.name, "new.json")
        link = os.path.join(self.dir.name, "link.json")
        os.symlink("new.json", link)
        store.save(Stock([Item("A-1", "Anvil", 5)]), link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(len(store.load(target)), 1)

    def test_refused_removal_is_retried_so_no_temp_file_stays(self):
        real_unlink = os.unlink
        for refusals in (1, store.UNLINK_ATTEMPTS - 1):
            for failing in ("os.replace", "os.fsync", "json.dump"):
                with self.subTest(refusals=refusals, failing=failing):
                    calls = []

                    def unlink(temp):
                        calls.append(temp)
                        if len(calls) <= refusals:
                            raise PermissionError("refused")
                        real_unlink(temp)

                    with mock.patch(failing, side_effect=OSError("save failed")), mock.patch("os.unlink", unlink):
                        with self.assertRaisesRegex(OSError, "save failed"):
                            store.save(Stock(), self.path)
                    self.assertEqual(os.listdir(self.dir.name), [])

    def test_persistent_refusal_keeps_the_error_and_names_the_leftover(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for failing in ("os.replace", "os.fsync", "json.dump"):
            with self.subTest(failing=failing):
                with mock.patch(failing, side_effect=OSError("save failed")), \
                        mock.patch("os.unlink", side_effect=PermissionError("refused")):
                    with self.assertRaises(OSError) as caught:
                        store.save(Stock(), self.path)
                self.assertEqual(str(caught.exception), "save failed")
                (leftover,) = [n for n in os.listdir(self.dir.name) if n != "stock.json"]
                self.assertIn(leftover, "\n".join(caught.exception.__notes__))
                os.unlink(os.path.join(self.dir.name, leftover))
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)

    def test_replacement_content_is_never_more_readable_than_the_file_it_replaces(self):
        old = os.umask(0o022)
        self.addCleanup(os.umask, old)
        real_fchmod = os.fchmod
        for mode in (0o600, 0o640, 0o400):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                seen = []

                def fchmod(fd, new_mode):
                    seen.append(stat.S_IMODE(os.fstat(fd).st_mode))
                    real_fchmod(fd, new_mode)

                with mock.patch("os.fchmod", fchmod):
                    store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(len(seen), 1)
                self.assertEqual(seen[0] & ~mode, 0)
                self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), mode)

    def test_failure_keeps_file_and_leaves_no_temp(self):
        store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
        with open(self.path, "rb") as stream:
            before = stream.read()
        for target in ("os.replace", "os.fsync", "json.dump"):
            with self.subTest(target), mock.patch(target, side_effect=OSError("boom")):
                with self.assertRaises(OSError):
                    store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
            with open(self.path, "rb") as stream:
                self.assertEqual(stream.read(), before)
            self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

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
