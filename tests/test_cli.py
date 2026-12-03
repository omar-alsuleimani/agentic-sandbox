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

    def test_find(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.assertEqual(self.run_cli("find", " anv "), (0, "A-1\t5\tAnvil\n", ""))
        self.assertEqual(self.run_cli("find", "zzz"), (0, "", ""))

    def test_find_orders_by_sku(self):
        for sku in ("C-3", "A-1", "B-2"):
            self.run_cli("add", sku, "Bolt " + sku, "1")
        code, out, _ = self.run_cli("find", "BOLT")
        self.assertEqual((code, [l.split("\t")[0] for l in out.splitlines()]), (0, ["A-1", "B-2", "C-3"]))

    def test_find_blank(self):
        code, out, err = self.run_cli("find", "  ")
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("stockroom: "))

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


if __name__ == "__main__":
    unittest.main()
