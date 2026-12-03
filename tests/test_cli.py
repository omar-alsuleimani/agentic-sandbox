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
        self.run_cli("add", "B-1", "Bolt", "2")
        code, out, _ = self.run_cli("report", "--low", "2")
        self.assertEqual(code, 0)
        self.assertIn("1 of 2 item(s)", out)
        self.assertNotIn("Anvil", out)

    def test_report_low_zero(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-1", "Bolt", "2")
        self.run_cli("remove", "B-1", "2")
        code, out, _ = self.run_cli("report", "--low", "0")
        self.assertEqual(code, 0)
        self.assertIn("B-1", out)
        self.assertNotIn("Anvil", out)
        self.assertIn("1 of 2 item(s)", out)

    def test_report_low_accepts_plain_digits(self):
        for good in ("0", "00", "10", "007"):
            self.assertEqual(self.run_cli("report", "--low", good)[0], 0)

    def test_report_low_invalid(self):
        for bad in ("-1", "x", "1.5", "1_0", "+5", " 5", "5 ", "5\n", "1e2", "٣", ""):
            self.assertEqual(self.run_cli("report", "--low", bad)[0], 2)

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
