import unittest

from stockroom import Item, Stock, UnknownItem


class StockTests(unittest.TestCase):
    def test_add_creates_then_increases(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 2)
        stock.add("A-1", "Ignored name", 3)
        self.assertEqual(stock.get("A-1"), Item("A-1", "Anvil", 5))

    def test_find(self):
        stock = Stock([Item("B", "Café", 1), Item("A", "Straße", 1), Item("C", "Anvil", 1)])
        self.assertEqual([i.sku for i in stock.find("STRASSE")], ["A"])
        self.assertEqual([i.sku for i in stock.find("café")], ["B"])
        self.assertEqual([i.sku for i in Stock([Item("B", "Café", 1)]).find("café")], ["B"])
        self.assertEqual([i.sku for i in stock.find("  a ")], ["A", "B", "C"])
        self.assertEqual(stock.find("zzz"), [])

    def test_find_blank(self):
        for text in ("", "  \t"):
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
