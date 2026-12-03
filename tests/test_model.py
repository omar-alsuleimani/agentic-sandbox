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

    def test_items_are_ordered_by_sku(self):
        stock = Stock([Item("B", "b", 1), Item("A", "a", 1)])
        self.assertEqual([item.sku for item in stock.items()], ["A", "B"])
        self.assertEqual(len(stock), 2)
        self.assertIn("A", stock)

    def test_add_refuses_anything_but_a_positive_int(self):
        stock = Stock()
        for bad in (0, -1, 2.0, 1.5, True, False, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stock.add("A-1", "Anvil", bad)
        self.assertNotIn("A-1", stock)

    def test_refused_add_leaves_a_known_item_alone(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 2)
        with self.assertRaises(ValueError):
            stock.add("A-1", "Anvil", -1)
        self.assertEqual(stock.get("A-1").quantity, 2)

    def test_remove_refuses_anything_but_a_positive_int(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 5)
        for bad in (0, -1, 2.0, True, False, "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stock.remove("A-1", bad)
        self.assertEqual(stock.get("A-1").quantity, 5)

    def test_remove_more_than_there_is(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 5)
        with self.assertRaises(InsufficientStock):
            stock.remove("A-1", 6)
        self.assertEqual(stock.get("A-1").quantity, 5)

    def test_remove_exactly_what_is_there_keeps_the_item_at_zero(self):
        stock = Stock()
        stock.add("A-1", "Anvil", 5)
        stock.remove("A-1", 5)
        self.assertIn("A-1", stock)
        self.assertEqual(stock.get("A-1").quantity, 0)

    def test_rename_keeps_name_and_quantity_and_reorders(self):
        stock = Stock([Item("A", "a", 2), Item("B", "b", 1)])
        item = stock.rename("A", "C")
        self.assertEqual(item, Item("C", "a", 2))
        self.assertIs(stock.get("C"), item)
        self.assertNotIn("A", stock)
        self.assertEqual([i.sku for i in stock.items()], ["B", "C"])

    def test_rename_unknown_item(self):
        stock = Stock([Item("A", "a", 1)])
        with self.assertRaises(UnknownItem):
            stock.rename("NOPE", "X")
        self.assertEqual(stock.items(), [Item("A", "a", 1)])

    def test_rename_rejects_taken_or_blank_sku_and_changes_nothing(self):
        for new in ("B", "", "  ", "\t"):
            stock = Stock([Item("A", "a", 1), Item("B", "b", 2)])
            with self.assertRaises(ValueError):
                stock.rename("A", new)
            self.assertEqual(stock.items(), [Item("A", "a", 1), Item("B", "b", 2)])

    def test_rename_to_the_same_blank_sku_is_a_no_op(self):
        stock = Stock([Item(" ", "a", 1)])
        self.assertEqual(stock.rename(" ", " "), Item(" ", "a", 1))
        self.assertEqual(stock.items(), [Item(" ", "a", 1)])

    def test_rename_to_the_same_sku_is_allowed(self):
        stock = Stock([Item("A", "a", 1)])
        self.assertEqual(stock.rename("A", "A"), Item("A", "a", 1))
        self.assertEqual(len(stock), 1)


if __name__ == "__main__":
    unittest.main()
