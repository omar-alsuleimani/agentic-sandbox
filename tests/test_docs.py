"""docs/cli.md describes the command line as it is."""
import os
import re
import unittest

from stockroom import cli

DOCS = os.path.join(os.path.dirname(__file__), "..", "docs", "cli.md")


def table(text, heading):
    """The rows of the table under `heading`, each as a list of cells, header and rule left out."""
    section = text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [line.strip().strip("|").split("|") for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in row] for row in rows[2:]]


class DocsTests(unittest.TestCase):
    def setUp(self):
        with open(DOCS, encoding="utf-8") as stream:
            self.text = stream.read()
        subparsers = next(a for a in cli.parser()._actions if a.dest == "command")
        self.commands = subparsers.choices

    def test_every_command_is_documented_in_order(self):
        documented = [re.match(r"`([\w-]+)", row[0]).group(1) for row in table(self.text, "Commands")]
        self.assertEqual(documented, sorted(self.commands))

    def test_every_option_is_documented(self):
        documented = {(row[0].strip("`"), re.match(r"`(--[\w-]+)", row[1]).group(1)) for row in table(self.text, "Options")}
        actual = {("every command", "--file")}
        for name, sub in self.commands.items():
            for action in sub._actions:
                for flag in action.option_strings:
                    if flag.startswith("--") and flag != "--help":
                        actual.add((name, flag))
        self.assertEqual(documented, actual)


if __name__ == "__main__":
    unittest.main()
