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
        stock = Stock([Item("LONG-SKU", "Nut", 9), Item("A-1", "Anvil", 1), Item("B", "Bolt", 2),
                       Item("C", "Cog", 3), Item("D", "Dial", 30)])
        self.assertEqual(report.render(stock, low=2),
                         "SKU       QTY  NAME\n"
                         "A-1         1  Anvil\n"
                         "B           2  Bolt\n"
                         "TOTAL       3  2 of 5 item(s)\n")

    def test_low_none_is_the_default_and_zero_is_a_threshold(self):
        stock = Stock([Item("A-1", "Anvil", 0), Item("B", "Bolt", 2)])
        self.assertEqual(report.render(stock, low=None), report.render(stock))
        self.assertEqual(report.render(stock, low=0),
                         "SKU       QTY  NAME\nA-1         0  Anvil\nTOTAL       0  1 of 2 item(s)\n")


if __name__ == "__main__":
    unittest.main()
