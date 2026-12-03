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

    def test_report_low(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        self.run_cli("add", "B-2", "Bolt", "1")
        code, out, _ = self.run_cli("report", "--low", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out, "SKU       QTY  NAME\nB-2         1  Bolt\nTOTAL       1  1 of 2 item(s)\n")
        self.assertEqual(self.run_cli("report", "--low", "0")[1].splitlines()[-1], "TOTAL       0  0 of 2 item(s)")

    def test_report_low_must_be_a_whole_number_of_zero_or_more(self):
        for bad in ("-1", "x", "1.5", ""):
            with unittest.mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(self.run_cli("report", "--low", bad)[0], 2, bad)

    def test_unknown_item_fails_with_a_message(self):
        code, out, err = self.run_cli("remove", "NOPE", "1")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "stockroom: no item with SKU NOPE\n")

    def test_a_command_line_that_is_not_understood(self):
        with unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(self.run_cli("frobnicate")[0], 2)

    def file_bytes(self):
        with open(self.file, "rb") as stream:
            return stream.read()

    def test_refused_commands_fail_and_leave_the_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        before = self.file_bytes()
        for argv in (("add", "A-1", "Anvil", "0"), ("add", "B-2", "Bolt", "-3"),
                     ("remove", "A-1", "0"), ("remove", "A-1", "-1"), ("remove", "A-1", "6")):
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith("stockroom: "), err)
                self.assertEqual(self.file_bytes(), before)

    def test_refused_add_creates_no_file(self):
        self.assertEqual(self.run_cli("add", "A-1", "Anvil", "0")[0], 1)
        self.assertFalse(os.path.exists(self.file))


if __name__ == "__main__":
    unittest.main()
