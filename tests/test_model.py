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


class FindTests(unittest.TestCase):
    def stock(self, *names):
        return Stock([Item(f"S-{i}", name, 1) for i, name in reversed(list(enumerate(names)))])

    def names(self, stock, text):
        return [item.name for item in stock.find(text)]

    def test_substring_ordered_by_sku(self):
        stock = self.stock("Big anvil", "Hammer", "Anvil")
        self.assertEqual(self.names(stock, "anvil"), ["Big anvil", "Anvil"])

    def test_case_folds_beyond_ascii(self):
        self.assertEqual(self.names(self.stock("Straße"), "STRASSE"), ["Straße"])

    def test_composition_either_way(self):
        self.assertEqual(self.names(self.stock("Café"), "café"), ["Café"])
        self.assertEqual(self.names(self.stock("Café"), "café"), ["Café"])

    def test_match_may_end_before_combining_marks(self):
        for name, text in [
            ("café", "cafe"),
            ("áb", "a"),
            ("ȩ́", "é"),
            ("x́̀", "x́"),
            ("Café", "cafe"),
            ("Ǻngstr", "a"),
        ]:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.names(self.stock(name), text), [name])

    def test_marks_must_still_be_carried(self):
        for name, text in [("ȩ", "é"), ("áb", "ab"), ("xe", "é")]:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.names(self.stock(name), text), [])

    def test_match_may_start_at_a_combining_mark(self):
        self.assertEqual(self.names(self.stock("áb"), "́b"), ["áb"])

    def test_search_marks_are_kept_and_contiguous(self):
        for name, text in [
            ("ab", "́b"),
            ("xb", "́b"),
            ("abc", "́"),
            ("àb", "́b"),
            ("áb", "̀b"),
            ("̀a", "́a"),
            ("á̀", "à"),
            ("á̀b", "́b"),
            ("á̀b", "̀́"),
            ("é", "ȩ"),
        ]:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.names(self.stock(name), text), [])

    def test_reordered_marks_of_different_classes_match(self):
        for name, text in [
            ("á̀", "̀"),
            ("ȩ́", "é"),
            ("ȩ́", "é"),
            ("ȩ́x", "̧x"),
            ("á̀b", "̀b"),
            ("á̀", "́"),
            ("̀a", "̀a"),
            ("áb", "́b"),
        ]:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.names(self.stock(name), text), [name])

    def test_strips_white_space(self):
        self.assertEqual(self.names(self.stock("Anvil"), "  nvi\t"), ["Anvil"])

    def test_blank_raises(self):
        for text in ("", "  \t\n"):
            with self.assertRaises(ValueError):
                Stock().find(text)


if __name__ == "__main__":
    unittest.main()
