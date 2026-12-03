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

    def test_a_command_line_that_is_not_understood(self):
        with unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(self.run_cli("frobnicate")[0], 2)

    def test_rename(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.assertEqual(self.run_cli("rename", "A-1", "A-2")[0], 0)
        self.assertEqual(self.run_cli("list"), (0, "A-2\t5\tAnvil\n", ""))

    def test_rename_unknown(self):
        code, out, err = self.run_cli("rename", "NOPE", "X")
        self.assertEqual((code, out, err), (1, "", "stockroom: no item with SKU NOPE\n"))

    def test_rename_failures_leave_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-2", "Bolt", "1")
        with open(self.file, "rb") as f:
            before = f.read()
        for new in ("B-2", " "):
            code, _, err = self.run_cli("rename", "A-1", new)
            self.assertEqual(code, 1)
            self.assertTrue(err.startswith("stockroom: "))
        with open(self.file, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_every_rename_failure_leaves_existing_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-2", "Bolt", "1")
        with open(self.file, "rb") as f:
            before = f.read()
        cases = (("NOPE", "X"), ("NOPE", " "), ("NOPE", "B-2"), ("A-1", "B-2"), ("A-1", ""), ("A-1", "\t"))
        for old, new in cases:
            code, out, err = self.run_cli("rename", old, new)
            self.assertEqual((code, out), (1, ""))
            if old == "NOPE":
                self.assertEqual(err, "stockroom: no item with SKU NOPE\n")
            else:
                self.assertTrue(err.startswith("stockroom: "))
            with open(self.file, "rb") as f:
                self.assertEqual(f.read(), before)


if __name__ == "__main__":
    unittest.main()
