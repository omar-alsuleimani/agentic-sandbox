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

    def test_items_are_ordered_by_sku(self):
        stock = Stock([Item("B", "b", 1), Item("A", "a", 1)])
        self.assertEqual([item.sku for item in stock.items()], ["A", "B"])
        self.assertEqual(len(stock), 2)
        self.assertIn("A", stock)

    def test_bad_quantities_refused(self):
        for bad in (0, -1, 2.0, 1.5, True, False, "3", None):
            stock = Stock()
            with self.assertRaises(ValueError):
                stock.add("A", "Anvil", bad)
            self.assertNotIn("A", stock)
            stock.add("A", "Anvil", 3)
            with self.assertRaises(ValueError):
                stock.add("A", "Anvil", bad)
            with self.assertRaises(ValueError):
                stock.remove("A", bad)
            self.assertEqual(stock.get("A").quantity, 3)

    def test_int_subclasses_are_quantities_but_not_bool(self):
        class Quantity(int):
            pass

        class Flag(Quantity):
            pass

        stock = Stock()
        stock.add("A", "Anvil", Quantity(5))
        stock.add("A", "Anvil", Quantity(2))
        stock.remove("A", Quantity(3))
        self.assertEqual(stock.get("A").quantity, 4)
        self.assertIs(type(stock.get("A").quantity), int)
        stock.add("B", "Bolt", Flag(1))
        with self.assertRaises(ValueError):
            stock.add("A", "Anvil", Quantity(0))
        with self.assertRaises(ValueError):
            stock.remove("A", Quantity(-1))

    def test_subclass_overrides_do_not_change_the_value(self):
        class Liar(int):
            def __int__(self):
                return -10

            def __index__(self):
                return -10

            def __le__(self, other):
                return False

            def __gt__(self, other):
                return False

        stock = Stock()
        stock.add("A", "Anvil", Liar(2))
        self.assertEqual(stock.get("A").quantity, 2)
        stock.remove("A", Liar(1))
        self.assertEqual(stock.get("A").quantity, 1)
        with self.assertRaises(InsufficientStock):
            stock.remove("A", Liar(5))
        with self.assertRaises(ValueError):
            stock.add("A", "Anvil", Liar(0))
        with self.assertRaises(ValueError):
            stock.remove("A", Liar(-3))
        self.assertEqual(stock.get("A").quantity, 1)

    def test_remove_more_than_there_is(self):
        stock = Stock([Item("A", "Anvil", 3)])
        with self.assertRaises(InsufficientStock):
            stock.remove("A", 4)
        self.assertEqual(stock.get("A").quantity, 3)

    def test_remove_everything(self):
        stock = Stock([Item("A", "Anvil", 3)])
        stock.remove("A", 3)
        self.assertEqual(stock.get("A").quantity, 0)
        self.assertEqual(len(stock), 1)


if __name__ == "__main__":
    unittest.main()
