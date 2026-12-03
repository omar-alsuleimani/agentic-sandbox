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
        names = ["Nut, hex", 'The "big" one', "two\nlines", "plain"]
        stock = Stock([Item(f"S-{n}", name, n) for n, name in enumerate(names)])
        text = report.render_csv(stock)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual([row[2] for row in rows[1:]], names)
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))

    def test_carriage_return_in_a_field_round_trips_and_rows_end_in_line_feed(self):
        stock = Stock([Item("A\r1", "one\rtwo\r\nthree", 1), Item("B-2", "Bolt", 2)])
        text = report.render_csv(stock)
        rows = list(csv.reader(io.StringIO(text, newline="")))
        self.assertEqual(rows[1], ["A\r1", "1", "one\rtwo\r\nthree"])
        self.assertEqual(text, 'sku,quantity,name\n"A\r1",1,"one\rtwo\r\nthree"\nB-2,2,Bolt\n')


if __name__ == "__main__":
    unittest.main()
