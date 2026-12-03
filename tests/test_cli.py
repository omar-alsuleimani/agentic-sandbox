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

    def test_refused_quantities_leave_the_file_untouched(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        with open(self.file, "rb") as stream:
            before = stream.read()
        for argv in (("add", "A-1", "Anvil", "0"), ("add", "NEW", "New", "-2"),
                     ("remove", "A-1", "0"), ("remove", "A-1", "-1"), ("remove", "A-1", "6")):
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith("stockroom: "))
                with open(self.file, "rb") as stream:
                    self.assertEqual(stream.read(), before)

    def test_quantities_that_are_not_whole_numbers_are_refused(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        with open(self.file, "rb") as stream:
            before = stream.read()
        for bad in ("2.0", "1.5", "True", "abc", "", "1e3", "0x10", "-1.5",
                    "-abc", "--bad", "-1e3", "-0x10", "-1_0", "-", "-h"):
            for argv in (("add", "A-1", "Anvil", bad), ("add", "NEW", "New", bad), ("remove", "A-1", bad)):
                with self.subTest(argv=argv):
                    code, out, err = self.run_cli(*argv)
                    self.assertEqual((code, out), (1, ""))
                    self.assertTrue(err.startswith("stockroom: "))
                    with open(self.file, "rb") as stream:
                        self.assertEqual(stream.read(), before)

    def test_every_form_int_reads_is_still_a_quantity(self):
        for text, count in ((" 5", 5), ("1_0", 10), ("٢", 2), ("+3", 3), ("5\n", 5)):
            with self.subTest(text=text):
                self.assertEqual(self.run_cli("add", "A-1", "Anvil", text)[0], 0)
                self.assertEqual(self.run_cli("remove", "A-1", text)[0], 0)
        self.assertEqual(self.run_cli("list"), (0, "A-1\t0\tAnvil\n", ""))

    def test_a_command_line_that_is_not_understood(self):
        with unittest.mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(self.run_cli("frobnicate")[0], 2)


if __name__ == "__main__":
    unittest.main()
