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
        stock = Stock([Item("LONGER-SKU", "Nut", 50), Item("A-1", "Anvil", 3), Item("B", "Bolt", 0)])
        self.assertEqual(report.render(stock, low=3), "SKU       QTY  NAME\n"
                                                      "A-1         3  Anvil\n"
                                                      "B           0  Bolt\n"
                                                      "TOTAL       3  2 of 3 item(s)\n")

    def test_low_none_matches_default(self):
        stock = Stock([Item("A-1", "Anvil", 3)])
        self.assertEqual(report.render(stock, low=None), report.render(stock))

    def test_low_matching_nothing(self):
        self.assertEqual(report.render(Stock([Item("A-1", "Anvil", 3)]), low=2),
                         "SKU       QTY  NAME\nTOTAL       0  0 of 1 item(s)\n")


if __name__ == "__main__":
    unittest.main()
