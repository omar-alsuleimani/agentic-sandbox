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

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        stock = Stock([Item("A", "Anvil", 5), Item("C", "Cog", 1)])
        item = stock.rename("A", "D")
        self.assertEqual(item, Item("D", "Anvil", 5))
        self.assertEqual([i.sku for i in stock.items()], ["C", "D"])
        self.assertNotIn("A", stock)

    def test_rename_to_the_same_sku(self):
        stock = Stock([Item("A", "Anvil", 5)])
        self.assertEqual(stock.rename("A", "A"), Item("A", "Anvil", 5))
        self.assertEqual(len(stock), 1)

    def test_rename_failures_change_nothing(self):
        stock = Stock([Item("A", "Anvil", 5), Item("C", "Cog", 1)])
        with self.assertRaises(UnknownItem):
            stock.rename("Z", "Y")
        for new in ("C", "", "  "):
            with self.assertRaises(ValueError):
                stock.rename("A", new)
        self.assertEqual([i.sku for i in stock.items()], ["A", "C"])
        self.assertEqual(stock.get("A"), Item("A", "Anvil", 5))


if __name__ == "__main__":
    unittest.main()
