import unittest

from stockroom import InsufficientStock, Item, Stock, UnknownItem


class StockTests(unittest.TestCase):
    def test_add_creates_then_increases(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 2)
        stock.add("A-1", "Ignored name", 3)
        self.assertEqual(stock.get("A-1"), Item("A-1", "Anvil", 5))

    def test_remove_decreases(self):
        stock = Stock([Item("A-1", "Anvil", 5)])
        self.assertEqual(stock.remove("A-1", 2).quantity, 3)

    def test_add_rejects_bad_quantities(self):
        for bad in (0, -1, 2.0, 1.5, True, False, "3", None):
            with self.subTest(bad=bad):
                stock = Stock([Item("A-1", "Anvil", 1)])
                with self.assertRaises(ValueError):
                    stock.add("A-1", "Anvil", bad)
                with self.assertRaises(ValueError):
                    stock.add("NEW", "New", bad)
                self.assertNotIn("NEW", stock)
                self.assertEqual(stock.get("A-1").quantity, 1)

    def test_remove_rejects_bad_quantities(self):
        for bad in (0, -1, 2.0, 1.5, True, False, "3", None):
            with self.subTest(bad=bad):
                stock = Stock([Item("A-1", "Anvil", 3)])
                with self.assertRaises(ValueError):
                    stock.remove("A-1", bad)
                self.assertEqual(stock.get("A-1").quantity, 3)

    def test_remove_more_than_there_is(self):
        stock = Stock([Item("A-1", "Anvil", 3)])
        with self.assertRaises(InsufficientStock):
            stock.remove("A-1", 4)
        self.assertEqual(stock.get("A-1").quantity, 3)

    def test_remove_everything_keeps_item(self):
        stock = Stock([Item("A-1", "Anvil", 3)])
        self.assertEqual(stock.remove("A-1", 3).quantity, 0)
        self.assertIn("A-1", stock)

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
