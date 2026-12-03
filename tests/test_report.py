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
        text = report.render_csv(Stock([Item("B-22", "Bolt", 40), Item("A-1", "Anvil", 5)]))
        self.assertEqual(text, "sku,quantity,name\nA-1,5,Anvil\nB-22,40,Bolt\n")

    def test_csv_empty(self):
        self.assertEqual(report.render_csv(Stock()), "sku,quantity,name\n")

    def test_csv_quoting_round_trip(self):
        names = ["Nut, hex", 'Bolt "M8"', "Two\nlines"]
        stock = Stock([Item(f"S-{i}", name, i) for i, name in enumerate(names)])
        text = report.render_csv(stock)
        self.assertNotIn("\r", text)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual([row[2] for row in rows[1:]], names)


if __name__ == "__main__":
    unittest.main()
