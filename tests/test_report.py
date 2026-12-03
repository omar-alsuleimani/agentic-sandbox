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

    def test_low_lists_only_low_items(self):
        stock = Stock([Item("LONGSKU-1", "Big", 50), Item("A-1", "Anvil", 1), Item("B-2", "Bolt", 2), Item("C-3", "Cog", 9)])
        self.assertEqual(report.render(stock, low=2),
                         "SKU       QTY  NAME\n"
                         "A-1         1  Anvil\n"
                         "B-2         2  Bolt\n"
                         "TOTAL       3  2 of 4 item(s)\n")

    def test_low_none_matches_full_report(self):
        stock = Stock([Item("A-1", "Anvil", 1)])
        self.assertEqual(report.render(stock, low=None), report.render(stock))

    def test_low_nothing_listed(self):
        self.assertEqual(report.render(Stock([Item("A-1", "Anvil", 5)]), low=0),
                         "SKU       QTY  NAME\nTOTAL       0  0 of 1 item(s)\n")


if __name__ == "__main__":
    unittest.main()
