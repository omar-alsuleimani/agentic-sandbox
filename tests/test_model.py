import unittest

from stockroom import Item, Stock, UnknownItem


class RenameToSameSkuTests(unittest.TestCase):
    def test_allowed_even_if_the_sku_is_blank(self):
        for sku in ("A-1", "", "  "):
            stock = Stock([Item(sku, "Anvil", 5)])
            self.assertIs(stock.rename(sku, sku), stock.get(sku))
            self.assertEqual([(i.sku, i.name, i.quantity) for i in stock.items()], [(sku, "Anvil", 5)])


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

    def test_rename(self):
        stock = Stock([Item("A", "a", 2), Item("B", "b", 1)])
        item = stock.rename("A", "C")
        self.assertEqual(item, Item("C", "a", 2))
        self.assertEqual([i.sku for i in stock.items()], ["B", "C"])
        self.assertNotIn("A", stock)

    def test_rename_to_same_sku(self):
        stock = Stock([Item("A", "a", 2)])
        self.assertEqual(stock.rename("A", "A"), Item("A", "a", 2))
        self.assertEqual(len(stock), 1)

    def test_rename_failures_change_nothing(self):
        stock = Stock([Item("A", "a", 2), Item("B", "b", 1)])
        with self.assertRaises(UnknownItem):
            stock.rename("X", "Y")
        for new in ("B", "", "  "):
            with self.assertRaises(ValueError):
                stock.rename("A", new)
        self.assertEqual(stock.items(), [Item("A", "a", 2), Item("B", "b", 1)])


if __name__ == "__main__":
    unittest.main()
