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


class CsvTests(unittest.TestCase):
    def test_header_and_rows_ordered_by_sku_without_total(self):
        text = report.render_csv(Stock([Item("B-22", "Bolt", 40), Item("A-1", "Anvil", 5)]))
        self.assertEqual(text, "sku,quantity,name\nA-1,5,Anvil\nB-22,40,Bolt\n")

    def test_empty_stock_is_only_the_header(self):
        self.assertEqual(report.render_csv(Stock()), "sku,quantity,name\n")

    def test_awkward_names_round_trip(self):
        names = ["Nut, hex", 'The "big" one', "two\nlines", ' padded ', ""]
        stock = Stock([Item(f"S-{i}", name, i) for i, name in enumerate(names)])
        text = report.render_csv(stock)
        self.assertNotIn("\r", text)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual([row[2] for row in rows[1:]], names)

    def test_carriage_return_in_a_field_is_kept_and_line_ends_stay_line_feeds(self):
        stock = Stock([Item("A-1", "hello\rworld", 1), Item("B-2", "a\r\nb", 2)])
        text = report.render_csv(stock)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual([row[2] for row in rows[1:]], ["hello\rworld", "a\r\nb"])
        self.assertTrue(text.startswith("sku,quantity,name\nA-1,1,"))
        self.assertTrue(text.endswith('"\n'))
        self.assertEqual(text.count("\r"), 2)

    def test_every_row_ends_with_a_single_line_feed(self):
        text = report.render_csv(Stock([Item("A-1", "Anvil", 5)]))
        self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))


if __name__ == "__main__":
    unittest.main()
