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

    def test_report_csv(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.assertEqual(self.run_cli("report", "--format", "csv"), (0, "sku,quantity,name\nA-1,5,Anvil\n", ""))

    def test_report_csv_bytes_have_single_line_feeds(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        raw = io.BytesIO()
        out = io.TextIOWrapper(raw, encoding="utf-8", newline="\r\n")  # translates like Windows stdout
        self.assertEqual(cli.main(["--file", self.file, "report", "--format", "csv"], out=out, err=io.StringIO()), 0)
        out.flush()
        self.assertEqual(raw.getvalue(), b"sku,quantity,name\nA-1,5,Anvil\n")

    def test_report_csv_with_carriage_return_fails(self):
        self.run_cli("add", "A-1", "one\rtwo", "5")
        status, out, err = self.run_cli("report", "--format", "csv")
        self.assertEqual((status, out), (1, ""))
        self.assertIn("carriage return", err)

    def test_report_text_is_default(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.assertEqual(self.run_cli("report", "--format", "text"), self.run_cli("report"))

    def test_report_unknown_format(self):
        self.assertEqual(self.run_cli("report", "--format", "xml")[0], 2)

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
