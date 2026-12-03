import unittest

from stockroom import Item, Stock, report


class ReportTests(unittest.TestCase):
    def test_lines_and_total(self):
        text = report.render(Stock([Item("B-22", "Bolt", 40), Item("A-1", "Anvil", 5)]))
        self.assertEqual(text, "SKU       QTY  NAME\n"
                               "A-1         5  Anvil\n"
                               "B-22       40  Bolt\n"
                               "TOTAL      45  2 item(s)\n")

    def test_empty_stock(self):
        self.assertEqual(report.render(Stock()), "SKU       QTY  NAME\nTOTAL       0  0 item(s)\n")

    def stock(self):
        return Stock([Item("A-1", "Anvil", 1), Item("LONG-SKU-9", "Rope", 50), Item("B-2", "Bolt", 2),
                      Item("C-3", "Cog", 9), Item("D-4", "Drill", 7)])

    def test_low_lists_only_items_at_or_below(self):
        self.assertEqual(report.render(self.stock(), low=2),
                         "SKU       QTY  NAME\n"
                         "A-1         1  Anvil\n"
                         "B-2         2  Bolt\n"
                         "TOTAL       3  2 of 5 item(s)\n")

    def test_low_width_comes_from_listed_items(self):
        text = report.render(self.stock(), low=60)
        self.assertTrue(text.startswith("SKU"+" "*12+"QTY  NAME\n"))
        self.assertEqual(report.render(self.stock(), low=1).splitlines()[0], "SKU       QTY  NAME")

    def test_low_none_matches_default(self):
        self.assertEqual(report.render(self.stock(), low=None), report.render(self.stock()))

    def test_low_nothing_listed(self):
        self.assertEqual(report.render(self.stock(), low=0), "SKU       QTY  NAME\nTOTAL       0  0 of 5 item(s)\n")


if __name__ == "__main__":
    unittest.main()
