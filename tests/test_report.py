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

    STOCK = [Item("LONG-SKU-1", "Anvil", 50), Item("B-2", "Bolt", 1), Item("A-1", "Nut", 2), Item("C-3", "Cog", 9), Item("D-4", "Dowel", 7)]

    def test_low_lists_items_at_or_below_the_threshold(self):
        text = report.render(Stock(self.STOCK), low=2)
        self.assertEqual(text, "SKU       QTY  NAME\n"
                               "A-1         2  Nut\n"
                               "B-2         1  Bolt\n"
                               "TOTAL       3  2 of 5 item(s)\n")

    def test_low_sku_column_follows_the_listed_items(self):
        text = report.render(Stock(self.STOCK), low=50)
        self.assertTrue(text.startswith("SKU         "))
        self.assertEqual(report.render(Stock(self.STOCK), low=1).splitlines()[0], "SKU       QTY  NAME")

    def test_low_matching_nothing(self):
        self.assertEqual(report.render(Stock(self.STOCK), low=0),
                         "SKU       QTY  NAME\nTOTAL       0  0 of 5 item(s)\n")

    def test_low_none_is_the_full_report(self):
        self.assertEqual(report.render(Stock(self.STOCK), low=None), report.render(Stock(self.STOCK)))


if __name__ == "__main__":
    unittest.main()
