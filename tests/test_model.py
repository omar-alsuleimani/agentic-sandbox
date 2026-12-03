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

    def test_unknown_item(self):
        with self.assertRaises(UnknownItem):
            Stock().remove("NOPE", 1)

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        stock = Stock([Item("A", "a", 3), Item("B", "b", 1)])
        item = stock.rename("A", "C")
        self.assertEqual(item, Item("C", "a", 3))
        self.assertIs(stock.get("C"), item)
        self.assertNotIn("A", stock)
        self.assertEqual([i.sku for i in stock.items()], ["B", "C"])

    def test_rename_unknown_item(self):
        stock = Stock([Item("A", "a", 3)])
        with self.assertRaises(UnknownItem):
            stock.rename("NOPE", "X")
        self.assertEqual(stock.items(), [Item("A", "a", 3)])

    def test_rename_refused_changes_nothing(self):
        for new in ("B", "", "  ", "\t\n", None):
            with self.subTest(new=new):
                stock = Stock([Item("A", "a", 3), Item("B", "b", 1)])
                with self.assertRaises(ValueError):
                    stock.rename("A", new)
                self.assertEqual(stock.items(), [Item("A", "a", 3), Item("B", "b", 1)])

    def test_rename_to_its_own_sku_is_allowed(self):
        stock = Stock([Item("A", "a", 3)])
        self.assertEqual(stock.rename("A", "A"), Item("A", "a", 3))
        self.assertEqual(stock.items(), [Item("A", "a", 3)])

    def test_items_are_ordered_by_sku(self):
        stock = Stock([Item("B", "b", 1), Item("A", "a", 1)])
        self.assertEqual([item.sku for item in stock.items()], ["A", "B"])
        self.assertEqual(len(stock), 2)
        self.assertIn("A", stock)

    def test_quantities_must_be_positive_whole_numbers(self):
        for bad in (0, -1, 2.0, 1.5, True, False, "3", None):
            with self.subTest(quantity=bad):
                stock = Stock([Item("A-1", "Anvil", 5)])
                with self.assertRaises(ValueError):
                    stock.add("A-1", "Anvil", bad)
                with self.assertRaises(ValueError):
                    stock.remove("A-1", bad)
                with self.assertRaises(ValueError):
                    stock.add("NEW", "New", bad)
                self.assertEqual(stock.get("A-1").quantity, 5)
                self.assertNotIn("NEW", stock)

    def test_remove_more_than_there_is_leaves_item_unchanged(self):
        stock = Stock([Item("A-1", "Anvil", 5)])
        with self.assertRaises(InsufficientStock):
            stock.remove("A-1", 6)
        self.assertEqual(stock.get("A-1").quantity, 5)

    def test_remove_everything_keeps_item_at_zero(self):
        stock = Stock([Item("A-1", "Anvil", 5)])
        stock.remove("A-1", 5)
        self.assertIn("A-1", stock)
        self.assertEqual(stock.get("A-1").quantity, 0)


if __name__ == "__main__":
    unittest.main()
