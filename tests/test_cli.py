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

    def test_report_low(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-2", "Bolt", "50")
        code, out, _ = self.run_cli("report", "--low", "5")
        self.assertEqual(code, 0)
        self.assertTrue(out.endswith("1 of 2 item(s)\n"))
        self.assertNotIn("Bolt", out)

    def test_report_low_zero_lists_only_empty_items(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-2", "Bolt", "2")
        self.run_cli("remove", "B-2", "2")
        code, out, _ = self.run_cli("report", "--low", "0")
        self.assertEqual(code, 0)
        self.assertIn("Bolt", out)
        self.assertNotIn("Anvil", out)
        self.assertTrue(out.endswith("TOTAL       0  1 of 2 item(s)\n"))

    def test_report_low_zero_with_nothing_empty(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        code, out, _ = self.run_cli("report", "--low", "0")
        self.assertEqual(code, 0)
        self.assertTrue(out.endswith("TOTAL       0  0 of 1 item(s)\n"))
        self.assertNotIn("Anvil", out)

    def test_report_low_includes_items_exactly_at_the_limit(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        code, out, _ = self.run_cli("report", "--low", "5")
        self.assertEqual(code, 0)
        self.assertIn("Anvil", out)

    def test_report_low_rejects_bad_values(self):
        for bad in ("-1", "x", "1.5", ""):
            self.assertEqual(self.run_cli("report", "--low", bad)[0], 2, bad)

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
