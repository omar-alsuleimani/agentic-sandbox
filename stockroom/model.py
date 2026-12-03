"""Items and the stock that holds them."""
import unicodedata
from dataclasses import dataclass


class UnknownItem(KeyError):
    """No item has this SKU."""


class InsufficientStock(ValueError):
    """More was asked for than is there."""


@dataclass
class Item:
    sku: str
    name: str
    quantity: int = 0


def _fold(text):
    """Text in a form that compares equal regardless of case and of composed or combining marks."""
    nfd = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFD", nfd.casefold())


def _contains(haystack, needle):
    """Whether `needle` is in `haystack`, without cutting a letter off from its combining marks."""
    start = haystack.find(needle)
    while start != -1:
        end = start + len(needle)
        if end == len(haystack) or not unicodedata.combining(haystack[end]):
            return True
        start = haystack.find(needle, start + 1)
    return False


class Stock:
    """Items by SKU. A SKU is compared exactly as written."""

    def __init__(self, items=()):
        self._items = {}
        for item in items:
            self._items[item.sku] = item

    def __len__(self):
        return len(self._items)

    def __contains__(self, sku):
        return sku in self._items

    def items(self):
        """Every item, ordered by SKU."""
        return [self._items[sku] for sku in sorted(self._items)]

    def get(self, sku):
        try:
            return self._items[sku]
        except KeyError:
            raise UnknownItem(sku) from None

    def add(self, sku, name, quantity):
        """Add `quantity` of an item. A new SKU creates the item; a known one keeps its name."""
        if sku in self._items:
            self._items[sku].quantity += quantity
        else:
            self._items[sku] = Item(sku, name, quantity)
        return self._items[sku]

    def find(self, text):
        """The items whose name contains `text`, ignoring case and combining-mark form, ordered by SKU."""
        needle = _fold(text.strip())
        if not needle:
            raise ValueError("nothing to search for")
        return [item for item in self.items() if _contains(_fold(item.name), needle)]

    def remove(self, sku, quantity):
        """Take `quantity` of an item out of stock."""
        item = self.get(sku)
        item.quantity -= quantity
        return item
