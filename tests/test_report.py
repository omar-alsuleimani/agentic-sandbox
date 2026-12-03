import csv
import io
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

    def test_csv(self):
        stock = Stock([Item("B-22", 'Bolt, "big"\nzinc', 40), Item("A-1", "Anvil", 5)])
        text = report.render_csv(stock)
        self.assertEqual(text, 'sku,quantity,name\nA-1,5,Anvil\nB-22,40,"Bolt, ""big""\nzinc"\n')
        self.assertNotIn("\r", text)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual(rows[2], ["B-22", "40", 'Bolt, "big"\nzinc'])

    def test_csv_empty(self):
        self.assertEqual(report.render_csv(Stock()), "sku,quantity,name\n")


if __name__ == "__main__":
    unittest.main()
