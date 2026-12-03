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

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        stock = Stock([Item("A-1", "Anvil", 5), Item("B-1", "Bolt", 7)])
        self.assertEqual(stock.rename("A-1", "C-1"), Item("C-1", "Anvil", 5))
        self.assertEqual([i.sku for i in stock.items()], ["B-1", "C-1"])
        self.assertNotIn("A-1", stock)

    def test_rename_to_same_sku(self):
        stock = Stock([Item("A-1", "Anvil", 5)])
        self.assertEqual(stock.rename("A-1", "A-1"), Item("A-1", "Anvil", 5))
        self.assertEqual(len(stock), 1)

    def test_rename_failures_change_nothing(self):
        for old, new, error in [("NOPE", "X", UnknownItem), ("A-1", "B-1", ValueError),
                                ("A-1", "", ValueError), ("A-1", "  ", ValueError)]:
            stock = Stock([Item("A-1", "Anvil", 5), Item("B-1", "Bolt", 7)])
            with self.assertRaises(error):
                stock.rename(old, new)
            self.assertEqual(stock.items(), [Item("A-1", "Anvil", 5), Item("B-1", "Bolt", 7)])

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
