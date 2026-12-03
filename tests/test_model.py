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

    def named(self, *names):
        return Stock([Item(f"S-{i}", name) for i, name in enumerate(names)])

    def test_find_substring_ordered_by_sku(self):
        stock = Stock([Item("B", "Big anvil"), Item("A", "Anvil"), Item("C", "Nail")])
        self.assertEqual([i.sku for i in stock.find("anvil")], ["A", "B"])

    def test_find_case_in_every_script(self):
        self.assertEqual(len(self.named("Straße").find("STRASSE")), 1)
        self.assertEqual(len(self.named("ΣΊΣΥΦΟΣ").find("σίσυφος")), 1)

    def test_find_composition(self):
        self.assertEqual(len(self.named("Caf\u00e9").find("cafe\u0301")), 1)
        self.assertEqual(len(self.named("Cafe\u0301").find("caf\u00e9")), 1)

    def test_find_base_letter_does_not_match_accented(self):
        self.assertEqual(self.named("Caf\u00e9", "Cafe\u0301").find("cafe"), [])

    def test_find_ignores_surrounding_whitespace(self):
        self.assertEqual(len(self.named("Anvil").find("  anvil\t")), 1)

    def test_find_blank_raises(self):
        for text in ("", "  \t\n"):
            with self.assertRaises(ValueError):
                Stock().find(text)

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
