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

    def read_file(self):
        with open(self.file, "rb") as stream:
            return stream.read()

    def test_rename(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.assertEqual(self.run_cli("rename", "A-1", "B-1"), (0, "", ""))
        self.assertEqual(self.run_cli("list"), (0, "B-1\t5\tAnvil\n", ""))
        self.assertEqual(self.run_cli("rename", "B-1", "B-1")[0], 0)

    def test_rename_unknown_item(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        before = self.read_file()
        code, out, err = self.run_cli("rename", "NOPE", "B-1")
        self.assertEqual((code, out, err), (1, "", "stockroom: no item with SKU NOPE\n"))
        self.assertEqual(self.read_file(), before)

    def test_rename_to_a_taken_or_blank_sku(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-1", "Bolt", "1")
        before = self.read_file()
        for new in ("B-1", "", "  "):
            code, out, err = self.run_cli("rename", "A-1", new)
            self.assertEqual((code, out), (1, ""))
            self.assertTrue(err.startswith("stockroom: "))
            self.assertEqual(self.read_file(), before)

    def test_a_command_line_that_is_not_understood(self):
        with unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(self.run_cli("frobnicate")[0], 2)


if __name__ == "__main__":
    unittest.main()
