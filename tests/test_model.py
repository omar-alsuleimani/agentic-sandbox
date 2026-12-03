import unittest

from stockroom import Item, Stock, UnknownItem


class StockTests(unittest.TestCase):
    def test_add_creates_then_increases(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 2)
        stock.add("A-1", "Ignored name", 3)
        self.assertEqual(stock.get("A-1"), Item("A-1", "Anvil", 5))

    def test_remove_decreases(self):
        stock = Stock([Item("A-1", "Anvil", 5)])
        self.assertEqual(stock.remove("A-1", 2).quantity, 3)

    def test_unknown_item(self):
        with self.assertRaises(UnknownItem):
            Stock().remove("NOPE", 1)

    def test_items_are_ordered_by_sku(self):
        stock = Stock([Item("B", "b", 1), Item("A", "a", 1)])
        self.assertEqual([item.sku for item in stock.items()], ["A", "B"])
        self.assertEqual(len(stock), 2)
        self.assertIn("A", stock)


class FindTests(unittest.TestCase):
    def setUp(self):
        self.stock = Stock([Item("B", "Stra\u00dfe", 1), Item("A", "Caf\u00e9 table", 1), Item("C", "Anvil", 1)])

    def skus(self, text):
        return [item.sku for item in self.stock.find(text)]

    def test_substring_ordered_by_sku(self):
        self.assertEqual(self.skus("a"), ["A", "B", "C"])

    def test_case_folds_beyond_ascii(self):
        self.assertEqual(self.skus("STRASSE"), ["B"])

    def test_composition_either_way(self):
        self.assertEqual(self.skus("cafe\u0301"), ["A"])
        stock = Stock([Item("X", "Cafe\u0301", 1)])
        self.assertEqual(len(stock.find("CAF\u00c9")), 1)

    def test_strips_white_space(self):
        self.assertEqual(self.skus("  anvil\n"), ["C"])

    def test_blank_raises(self):
        for text in ("", "  \t"):
            with self.assertRaises(ValueError):
                self.stock.find(text)


if __name__ == "__main__":
    unittest.main()
