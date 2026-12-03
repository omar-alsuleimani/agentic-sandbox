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


class FindTests(unittest.TestCase):
    def stock(self, *names):
        return Stock([Item(f"S-{i}", name) for i, name in reversed(list(enumerate(names)))])

    def test_substring_ordered_by_sku(self):
        stock = self.stock("Big anvil", "Hammer", "Anvil")
        self.assertEqual([i.sku for i in stock.find("anvil")], ["S-0", "S-2"])

    def test_no_match(self):
        self.assertEqual(self.stock("Anvil").find("saw"), [])

    def test_case_in_every_script(self):
        self.assertEqual(len(self.stock("Stra\u00dfe").find("STRASSE")), 1)
        self.assertEqual(len(self.stock("STRASSE").find("stra\u00dfe")), 1)
        self.assertEqual(len(self.stock("\u03a3\u039f\u03a6\u039f\u03a3").find("\u03c3\u03bf")), 1)

    def test_composed_and_decomposed(self):
        self.assertEqual(len(self.stock("Caf\u00e9").find("cafe\u0301")), 1)
        self.assertEqual(len(self.stock("Cafe\u0301").find("caf\u00c9")), 1)
        self.assertEqual(self.stock("Cafe").find("caf\u00e9"), [])

    def test_surrounding_white_space_ignored(self):
        self.assertEqual(len(self.stock("Anvil").find("  nvi\t\n")), 1)
        self.assertEqual(self.stock("Big anvil").find(" big anvil "), self.stock("Big anvil").items())

    def test_blank_raises(self):
        for text in ("", "   ", "\t\n"):
            with self.assertRaises(ValueError):
                self.stock("Anvil").find(text)


if __name__ == "__main__":
    unittest.main()
