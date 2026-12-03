import io
import os
import tempfile
import unittest
import unittest.mock

from stockroom import cli


class CliTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = os.path.join(self.dir.name, "stock.json")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = cli.main(["--file", self.file, *argv], out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def test_add_list_remove(self):
        self.assertEqual(self.run_cli("add", "A-1", "Anvil", "5")[0], 0)
        self.assertEqual(self.run_cli("remove", "A-1", "2")[0], 0)
        self.assertEqual(self.run_cli("list"), (0, "A-1\t3\tAnvil\n", ""))

    def test_report(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        code, out, _ = self.run_cli("report")
        self.assertEqual(code, 0)
        self.assertIn("TOTAL", out)

    def test_unknown_item_fails_with_a_message(self):
        code, out, err = self.run_cli("remove", "NOPE", "1")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "stockroom: no item with SKU NOPE\n")

    def test_refused_quantities_fail_and_leave_the_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        with open(self.file, "rb") as stream:
            before = stream.read()
        for argv in (("add", "A-1", "Anvil", "0"), ("add", "A-1", "Anvil", "-3"), ("add", "NEW", "New", "0"),
                     ("remove", "A-1", "0"), ("remove", "A-1", "-1"), ("remove", "A-1", "6"),
                     ("add", "A-1", "Anvil", "2.0"), ("add", "NEW", "New", "2.5"), ("add", "A-1", "Anvil", "abc"),
                     ("remove", "A-1", "2.0"), ("remove", "A-1", "1.5"), ("remove", "A-1", "abc")):
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith("stockroom: "))
                with open(self.file, "rb") as stream:
                    self.assertEqual(stream.read(), before)

    def test_rename(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-1", "Bolt", "2")
        self.assertEqual(self.run_cli("rename", "A-1", "C-1"), (0, "", ""))
        self.assertEqual(self.run_cli("list"), (0, "B-1\t2\tBolt\nC-1\t5\tAnvil\n", ""))
        self.assertEqual(self.run_cli("rename", "C-1", "C-1")[0], 0)

    def test_rename_unknown_item(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        code, out, err = self.run_cli("rename", "NOPE", "X")
        self.assertEqual((code, out, err), (1, "", "stockroom: no item with SKU NOPE\n"))

    def test_refused_renames_fail_and_leave_the_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-1", "Bolt", "2")
        with open(self.file, "rb") as stream:
            before = stream.read()
        for argv in (("rename", "A-1", "B-1"), ("rename", "A-1", ""), ("rename", "A-1", "   "),
                     ("rename", "NOPE", "X")):
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith("stockroom: "))
                with open(self.file, "rb") as stream:
                    self.assertEqual(stream.read(), before)

    def test_a_command_line_that_is_not_understood(self):
        with unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(self.run_cli("frobnicate")[0], 2)


if __name__ == "__main__":
    unittest.main()
