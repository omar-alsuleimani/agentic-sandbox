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


class RenameTests(unittest.TestCase):
    def stock(self):
        return Stock([Item("A", "a", 1), Item("C", "c", 2)])

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        stock = self.stock()
        item = stock.rename("A", "D")
        self.assertEqual(item, Item("D", "a", 1))
        self.assertEqual([i.sku for i in stock.items()], ["C", "D"])
        self.assertNotIn("A", stock)

    def test_rename_to_same_sku_changes_nothing(self):
        stock = self.stock()
        self.assertEqual(stock.rename("A", "A"), Item("A", "a", 1))
        self.assertEqual(len(stock), 2)

    def test_rename_failures_change_nothing(self):
        for old, new, error in [("X", "Z", UnknownItem), ("A", "C", ValueError),
                                ("A", "", ValueError), ("A", "  ", ValueError)]:
            stock = self.stock()
            with self.assertRaises(error):
                stock.rename(old, new)
            self.assertEqual(stock.items(), [Item("A", "a", 1), Item("C", "c", 2)])


if __name__ == "__main__":
    unittest.main()
