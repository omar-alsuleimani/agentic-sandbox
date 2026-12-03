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

    def test_low_lists_only_items_at_or_below(self):
        stock = Stock([Item("LONGSKU-1", "Anvil", 9), Item("B", "Bolt", 1), Item("C", "Cog", 2)])
        self.assertEqual(report.render(stock, low=2), "SKU       QTY  NAME\n"
                                                      "B           1  Bolt\n"
                                                      "C           2  Cog\n"
                                                      "TOTAL       3  2 of 3 item(s)\n")

    def test_low_with_nothing_listed(self):
        self.assertEqual(report.render(Stock([Item("A-1", "Anvil", 5)]), low=0),
                         "SKU       QTY  NAME\nTOTAL       0  0 of 1 item(s)\n")

    def test_low_includes_the_threshold(self):
        self.assertIn("A-1         5  Anvil", report.render(Stock([Item("A-1", "Anvil", 5)]), low=5))


if __name__ == "__main__":
    unittest.main()
