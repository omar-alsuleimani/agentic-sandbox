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

    def test_find_orders_by_sku_and_matches_part_of_a_name(self):
        stock = Stock([Item("B-2", "Big anvil"), Item("A-1", "Anvil"), Item("C-3", "Hammer")])
        self.assertEqual([i.sku for i in stock.find("anvil")], ["A-1", "B-2"])
        self.assertEqual(stock.find("zzz"), [])

    def test_find_ignores_case_in_every_script(self):
        stock = Stock([Item("A-1", "Stra\u00dfe"), Item("A-2", "\u0398\u0395\u03a3")])
        self.assertEqual([i.sku for i in stock.find("STRASSE")], ["A-1"])
        self.assertEqual([i.sku for i in stock.find("\u03b8\u03b5")], ["A-2"])

    def test_find_ignores_composition(self):
        stock = Stock([Item("A-1", "Caf\u00e9"), Item("A-2", "Cafe\u0301 bar")])
        self.assertEqual([i.sku for i in stock.find("cafe\u0301")], ["A-1", "A-2"])
        self.assertEqual([i.sku for i in stock.find("caf\u00e9")], ["A-1", "A-2"])
        self.assertEqual(stock.find("cafe"), [])

    def test_find_ignores_surrounding_white_space(self):
        stock = Stock([Item("A-1", "Anvil")])
        self.assertEqual(len(stock.find("  anvil\t\n")), 1)

    def test_find_blank_text_raises(self):
        for text in ("", "   ", "\t\n"):
            with self.assertRaises(ValueError):
                Stock([Item("A-1", "Anvil")]).find(text)


if __name__ == "__main__":
    unittest.main()
