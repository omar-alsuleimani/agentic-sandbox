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

    def test_refused_commands_leave_file_alone(self):
        self.run_cli("add", "A-1", "Anvil", "5")
        with open(self.file, "rb") as f:
            before = f.read()
        for argv in (("add", "A-1", "Anvil", "0"), ("add", "B-1", "Bolt", "-2"),
                     ("add", "A-1", "Anvil", "2.0"), ("add", "B-1", "Bolt", "1.5"),
                     ("add", "B-1", "Bolt", "abc"), ("add", "B-1", "Bolt", ""),
                     ("add", "B-1", "Bolt", "1e3"),
                     ("remove", "A-1", "2.0"), ("remove", "A-1", "1.5"),
                     ("remove", "A-1", "abc"), ("remove", "A-1", ""),
                     ("add", "B-1", "Bolt", "-1e3"), ("add", "B-1", "Bolt", "-abc"),
                     ("add", "B-1", "Bolt", "--bad"), ("add", "B-1", "Bolt", "-2.0.0"),
                     ("add", "B-1", "Bolt", "-h"),
                     ("remove", "A-1", "-1e3"), ("remove", "A-1", "-abc"),
                     ("remove", "A-1", "--bad"), ("remove", "A-1", "-2.0.0"),
                     ("remove", "A-1", "-h"),
                     ("remove", "A-1", "0"), ("remove", "A-1", "-1"), ("remove", "A-1", "6")):
            code, _, err = self.run_cli(*argv)
            self.assertEqual(code, 1, argv)
            self.assertTrue(err.startswith("stockroom: "), argv)
            with open(self.file, "rb") as f:
                self.assertEqual(f.read(), before, argv)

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
