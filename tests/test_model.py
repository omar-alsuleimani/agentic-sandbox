import unittest

from stockroom import Item, Stock, UnknownItem
from stockroom.model import InsufficientStock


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

    def test_bad_quantities_are_refused(self):
        for bad in (0, -1, 1.5, 2.0, True, False, "3", None):
            stock = Stock()
            with self.assertRaises(ValueError):
                stock.add("A", "Anvil", bad)
            self.assertNotIn("A", stock)
            stock.add("A", "Anvil", 2)
            with self.assertRaises(ValueError):
                stock.remove("A", bad)
            self.assertEqual(stock.get("A").quantity, 2)

    def test_int_subclass_is_a_quantity(self):
        class Count(int):
            pass

        stock = Stock()
        stock.add("A", "Anvil", Count(3))
        stock.remove("A", Count(1))
        self.assertEqual(stock.get("A").quantity, 2)
        with self.assertRaises(ValueError):
            stock.add("A", "Anvil", Count(0))

    def test_remove_more_than_there_is(self):
        stock = Stock([Item("A", "Anvil", 2)])
        with self.assertRaises(InsufficientStock):
            stock.remove("A", 3)
        self.assertEqual(stock.get("A").quantity, 2)
        stock.remove("A", 2)
        self.assertIn("A", stock)
        self.assertEqual(stock.get("A").quantity, 0)

    def test_items_are_ordered_by_sku(self):
        stock = Stock([Item("B", "b", 1), Item("A", "a", 1)])
        self.assertEqual([item.sku for item in stock.items()], ["A", "B"])
        self.assertEqual(len(stock), 2)
        self.assertIn("A", stock)


if __name__ == "__main__":
    unittest.main()
