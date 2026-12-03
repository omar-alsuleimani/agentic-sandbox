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
            with self.subTest(target=target):
                with mock.patch(target, side_effect=OSError("boom")):
                    with self.assertRaises(OSError):
                        store.save(Stock([Item("B-2", "Bolt", 1)]), self.path)
                with open(self.path, "rb") as stream:
                    self.assertEqual(stream.read(), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    def test_save_fsyncs_before_replace(self):
        calls = []
        real_fsync, real_replace = os.fsync, os.replace

        def fsync(fd):
            calls.append("fsync")
            real_fsync(fd)

        def replace(src, dst):
            calls.append("replace")
            real_replace(src, dst)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            store.save(Stock(), self.path)
        self.assertEqual(calls, ["fsync", "replace"])

    def test_content_is_flushed_before_fsync(self):
        stock = Stock([Item("A-1", "Anvil", 5), Item("Ü-2", "Überzug", 1)])
        store.save(stock, self.path)
        with open(self.path, "rb") as stream:
            expected = stream.read()
        seen = []
        real_fsync = os.fsync

        def fsync(fd):
            (temp,) = [n for n in os.listdir(self.dir.name) if n.endswith(".tmp")]
            with open(os.path.join(self.dir.name, temp), "rb") as stream:
                seen.append(stream.read())
            real_fsync(fd)

        for target in (self.path, os.path.join(self.dir.name, "new.json")):
            seen.clear()
            with mock.patch("os.fsync", fsync):
                store.save(stock, target)
            self.assertEqual(seen, [expected])

    def test_temp_file_is_in_the_stock_files_directory(self):
        real_replace = os.replace
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        real_link = os.path.join(self.dir.name, "link.json")
        target = os.path.join(other.name, "target.json")
        os.symlink(target, real_link)
        sub = os.path.join(self.dir.name, "sub")
        os.mkdir(sub)
        cases = [(self.path, self.dir.name), (os.path.join(sub, "s.json"), sub), (real_link, other.name)]
        for path, directory in cases:
            with self.subTest(path=path):
                sources = []

                def replace(src, dst):
                    sources.append(os.path.dirname(os.path.realpath(src)))
                    real_replace(src, dst)

                with mock.patch("os.replace", replace):
                    store.save(Stock(), path)
                self.assertEqual(sources, [os.path.realpath(directory)])

    @unittest.skipIf(os.name == "nt", "symbolic links")
    def test_symlinked_stock_file_is_written_through(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        target = os.path.join(other.name, "target.json")
        middle = os.path.join(self.dir.name, "middle.json")
        os.symlink(target, middle)
        os.symlink("middle.json", self.path)
        for path in (self.path, middle):
            for existing in (False, True):
                with self.subTest(path=path, existing=existing):
                    if not existing and os.path.exists(target):
                        os.unlink(target)  # dangling link: save creates the target
                    store.save(Stock([Item("A-1", "Anvil", 5)]), path)
                    self.assertTrue(os.path.islink(self.path))
                    self.assertTrue(os.path.islink(middle))
                    self.assertEqual(store.load(target).items(), [Item("A-1", "Anvil", 5)])
                    self.assertEqual(sorted(os.listdir(other.name)), ["target.json"])

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_temp_file_is_never_wider_than_the_stock_file(self):
        old = os.umask(0o022)
        self.addCleanup(os.umask, old)
        real_dump = json.dump
        for mode in (0o600, 0o400, 0o640, 0o660):
            with self.subTest(mode=mode):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                modes = []

                def dump(data, stream, **kwargs):
                    modes.append(os.fstat(stream.fileno()).st_mode & 0o777)
                    real_dump(data, stream, **kwargs)

                with mock.patch("json.dump", dump):
                    store.save(Stock(), self.path)
                self.assertEqual(modes, [mode])
                self.assertEqual(os.stat(self.path).st_mode & 0o777, mode)

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_special_permission_bits_are_kept(self):
        for mode in (0o4600, 0o2640, 0o6750, 0o1644):
            with self.subTest(mode=oct(mode)):
                store.save(Stock(), self.path)
                try:
                    os.chmod(self.path, mode)
                except OSError:
                    continue  # this system does not allow the bit here
                if stat.S_IMODE(os.stat(self.path).st_mode) != mode:
                    continue
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), mode)

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_special_bits_cleared_by_writing_are_restored(self):
        # Some file systems refuse special bits, so fake the existing file's mode and
        # check that the last thing done to the temporary file's mode is the original.
        store.save(Stock(), self.path)
        real_stat, real_chmod, real_dump = os.stat, os.chmod, json.dump
        events = []

        for mode in (0o4600, 0o2640, 0o6750, 0o1644):
            with self.subTest(mode=oct(mode)):
                events.clear()

                def fake_stat(path, *args, **kwargs):
                    result = real_stat(path, *args, **kwargs)
                    if path == os.path.realpath(self.path):
                        return os.stat_result((stat.S_IFREG | mode,) + tuple(result)[1:])
                    return result

                def chmod(path, new_mode):
                    events.append(("chmod", new_mode))
                    real_chmod(path, new_mode & 0o777)

                def dump(*args, **kwargs):
                    events.append(("write",))
                    real_dump(*args, **kwargs)

                with mock.patch("os.stat", fake_stat), mock.patch("os.chmod", chmod), \
                        mock.patch("json.dump", dump):
                    store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(events, [("chmod", mode), ("write",), ("chmod", mode)])

    @unittest.skipUnless(os.path.isdir("/dev/fd"), "needs /dev/fd")
    def test_failed_save_closes_its_descriptor(self):
        store.save(Stock(), self.path)
        before = len(os.listdir("/dev/fd"))
        real_chmod = os.chmod
        calls = []

        def second_chmod_fails(path, mode):
            calls.append(path)
            if len(calls) % 2 == 0:
                raise OSError("boom")
            real_chmod(path, mode)

        for target, side_effect in (("os.chmod", OSError("boom")), ("json.dump", OSError("boom")),
                                    ("os.fsync", OSError("boom")), ("os.chmod", second_chmod_fails)):
            with self.subTest(target=target):
                for _ in range(5):
                    with mock.patch(target, side_effect=side_effect):
                        with self.assertRaises(OSError):
                            store.save(Stock(), self.path)
                self.assertEqual(len(os.listdir("/dev/fd")), before)
                self.assertEqual(os.listdir(self.dir.name), ["stock.json"])

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_existing_file_keeps_permissions(self):
        for mode in (0o600, 0o640):
            with self.subTest(mode=mode):
                store.save(Stock(), self.path)
                os.chmod(self.path, mode)
                store.save(Stock([Item("A-1", "Anvil", 5)]), self.path)
                self.assertEqual(os.stat(self.path).st_mode & 0o777, mode)

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_new_file_follows_umask(self):
        old = os.umask(0o027)
        try:
            store.save(Stock(), self.path)
        finally:
            os.umask(old)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o640)


if __name__ == "__main__":
    unittest.main()
