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

    def test_low(self):
        stock = Stock([Item("B-22", "Bolt", 40), Item("A-1", "Anvil", 1), Item("LONGSKU-9", "Nut", 2)])
        self.assertEqual(report.render(stock, low=2),
                         "SKU           QTY  NAME\n"
                         "A-1             1  Anvil\n"
                         "LONGSKU-9       2  Nut\n"
                         "TOTAL           3  2 of 3 item(s)\n")
        self.assertEqual(report.render(stock, low=1),
                         "SKU       QTY  NAME\nA-1         1  Anvil\nTOTAL       1  1 of 3 item(s)\n")
        self.assertEqual(report.render(stock, low=0), "SKU       QTY  NAME\nTOTAL       0  0 of 3 item(s)\n")


if __name__ == "__main__":
    unittest.main()
