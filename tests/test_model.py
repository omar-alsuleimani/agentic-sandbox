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
    def setUp(self):
        self.stock = Stock([Item("A-1", "Anvil", 5), Item("B-2", "Bolt", 7)])

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        item = self.stock.rename("A-1", "C-3")
        self.assertEqual((item.sku, item.name, item.quantity), ("C-3", "Anvil", 5))
        self.assertEqual([i.sku for i in self.stock.items()], ["B-2", "C-3"])
        self.assertNotIn("A-1", self.stock)

    def test_unknown_old(self):
        with self.assertRaises(UnknownItem):
            self.stock.rename("NOPE", "X")
        self.assertEqual(len(self.stock), 2)

    def test_taken_or_blank_new_changes_nothing(self):
        for new in ("B-2", "", "  "):
            with self.assertRaises(ValueError):
                self.stock.rename("A-1", new)
        self.assertEqual([i.sku for i in self.stock.items()], ["A-1", "B-2"])
        self.assertEqual(self.stock.get("A-1").quantity, 5)

    def test_rename_to_same_sku(self):
        self.assertEqual(self.stock.rename("A-1", "A-1").sku, "A-1")
        self.assertEqual(len(self.stock), 2)

    def test_rename_to_same_blank_sku_is_allowed(self):
        stock = Stock([Item(" ", "Odd", 1), Item("B-2", "Bolt", 7)])
        self.assertEqual(stock.rename(" ", " ").sku, " ")
        with self.assertRaises(ValueError):
            stock.rename("B-2", " ")
        self.assertEqual([i.sku for i in stock.items()], [" ", "B-2"])


if __name__ == "__main__":
    unittest.main()
