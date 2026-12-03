import unittest

from stockroom import Item, Stock, UnknownItem


class StockTests(unittest.TestCase):
    def test_find(self):
        stock = Stock([Item("B", "Stra\u00dfe", 1), Item("A", "Caf\u00e9 table", 1), Item("C", "Cafe\u0301 chair", 1), Item("D", "Anvil", 1)])
        self.assertEqual([i.sku for i in stock.find("STRASSE")], ["B"])
        self.assertEqual([i.sku for i in stock.find("cafe\u0301")], ["A", "C"])
        self.assertEqual([i.sku for i in stock.find("caf\u00e9")], ["A", "C"])
        self.assertEqual([i.sku for i in stock.find("  ANV ")], ["D"])
        self.assertEqual(stock.find("zzz"), [])
        for blank in ("", " \t\n"):
            with self.assertRaises(ValueError):
                stock.find(blank)

    def test_find_orders_matches_by_sku_whatever_the_insertion_order(self):
        names = {"C-3": "Cafe\u0301 chair", "B-2": "CAF\u00c9 table", "A-1": "caf\u00e9", "a-0": "Cafe\u0301 lamp", "D-4": "Anvil"}
        for order in (sorted(names, reverse=True), sorted(names), ["B-2", "a-0", "C-3", "A-1", "D-4"]):
            stock = Stock([Item(sku, names[sku]) for sku in order])
            self.assertEqual([i.sku for i in stock.find("cafe\u0301")], ["A-1", "B-2", "C-3", "a-0"])
            self.assertEqual([i.sku for i in stock.find(" CAF\u00c9 ")], ["A-1", "B-2", "C-3", "a-0"])

    def test_find_orders_by_sku_not_by_name(self):
        stock = Stock([Item("3", "Bolt"), Item("1", "Nut bolt"), Item("2", "Anchor bolt")])
        self.assertEqual([i.sku for i in stock.find("BOLT")], ["1", "2", "3"])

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


if __name__ == "__main__":
    unittest.main()
