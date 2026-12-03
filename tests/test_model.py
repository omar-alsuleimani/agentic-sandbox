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


class FindTests(unittest.TestCase):
    def stock(self):
        return Stock([Item("B-2", "Straße", 1), Item("A-1", "Caf\u00e9 table", 1), Item("C-3", "Cafe", 1)])

    def test_ordered_by_sku_and_substring(self):
        self.assertEqual([i.sku for i in self.stock().find("a")], ["A-1", "B-2", "C-3"])

    def test_case_in_every_script(self):
        self.assertEqual([i.sku for i in self.stock().find("STRASSE")], ["B-2"])

    def test_composition(self):
        self.assertEqual([i.sku for i in self.stock().find("cafe\u0301")], ["A-1"])
        stock = Stock([Item("X", "Cafe\u0301", 1)])
        self.assertEqual(len(stock.find("Caf\u00e9")), 1)

    def test_white_space_ignored(self):
        self.assertEqual([i.sku for i in self.stock().find("  cafe ")], ["C-3"])

    def test_blank_raises(self):
        for text in ("", "  \t\n"):
            with self.assertRaises(ValueError):
                self.stock().find(text)


if __name__ == "__main__":
    unittest.main()
