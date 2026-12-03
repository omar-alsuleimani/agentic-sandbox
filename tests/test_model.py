import unittest

from stockroom import Item, Stock, UnknownItem


class StockTests(unittest.TestCase):
    def test_add_creates_then_increases(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 2)
        stock.add("A-1", "Ignored name", 3)
        self.assertEqual(stock.get("A-1"), Item("A-1", "Anvil", 5))

    def test_find(self):
        stock = Stock([Item("B", "Straße"), Item("A", "Caf\u00e9 table"), Item("C", "Anvil")])
        self.assertEqual([i.sku for i in stock.find("STRASSE")], ["B"])
        self.assertEqual([i.sku for i in stock.find("café")], ["A"])
        self.assertEqual([i.sku for i in stock.find("  \u00e9 T ")], ["A"])
        self.assertEqual([i.sku for i in stock.find("A")], ["A", "B", "C"])
        self.assertEqual([i.sku for i in stock.find("cafe")], ["A"])

    def test_find_matches_literal_substrings_before_combining_marks(self):
        for name in ("Cafe\u0301", "Caf\u00e9"):
            stock = Stock([Item("A", name), Item("B", "Nope")])
            for text in ("Cafe", "caf", "CAFE\u0301", "Caf\u00e9", "fe"):
                self.assertEqual([i.sku for i in stock.find(text)], ["A"], (name, text))
        stock = Stock([Item("A", "Straße"), Item("B", "Niño")])
        self.assertEqual([i.sku for i in stock.find("nin")], ["B"])
        self.assertEqual([i.sku for i in stock.find("STRASS")], ["A"])

    def test_find_decomposed_name(self):
        stock = Stock([Item("A", "Café")])
        self.assertEqual(len(stock.find("caf\u00c9")), 1)

    def test_find_blank(self):
        for text in ("", " \t\n"):
            with self.assertRaises(ValueError):
                Stock().find(text)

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


if __name__ == "__main__":
    unittest.main()
