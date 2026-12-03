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


class RenderCsvTests(unittest.TestCase):
    def test_header_and_rows_ordered_by_sku_without_total(self):
        text = report.render_csv(Stock([Item("B-22", "Bolt", 40), Item("A-1", "Anvil", 5)]))
        self.assertEqual(text, "sku,quantity,name\nA-1,5,Anvil\nB-22,40,Bolt\n")

    def test_empty_stock_is_only_the_header(self):
        self.assertEqual(report.render_csv(Stock()), "sku,quantity,name\n")

    def test_awkward_names_round_trip(self):
        names = ["Nuts, bolts", 'The "best" anvil', "Two\nlines", ' padded ']
        stock = Stock([Item(f"S-{n}", name, n) for n, name in enumerate(names)])
        text = report.render_csv(stock)
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual(rows[0], ["sku", "quantity", "name"])
        self.assertEqual([row[2] for row in rows[1:]], names)

    def test_carriage_return_in_a_field_is_kept_and_adds_no_line_ending(self):
        text = report.render_csv(Stock([Item("A\r1", "x\ry", 1)]))
        self.assertEqual(text, 'sku,quantity,name\n"A\r1",1,"x\ry"\n')
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual(rows[1], ["A\r1", "1", "x\ry"])
        self.assertNotIn("\r\n", text)


if __name__ == "__main__":
    unittest.main()
