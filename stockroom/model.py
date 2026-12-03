"""Items and the stock that holds them."""
import unicodedata
from dataclasses import dataclass


class UnknownItem(KeyError):
    """No item has this SKU."""


class InsufficientStock(ValueError):
    """More was asked for than is there."""


def _fold(text):
    """`text` in a form that compares equal whatever its case or composition."""
    nfc = unicodedata.normalize
    return nfc("NFC", nfc("NFC", text).casefold())


@dataclass
class Item:
    sku: str
    name: str
    quantity: int = 0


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

    def remove(self, sku, quantity):
        """Take `quantity` of an item out of stock."""
        item = self.get(sku)
        item.quantity -= quantity
        return item

    def find(self, text):
        """The items whose name contains `text`, ordered by SKU.

        Case is ignored in every script, and a character counts as the same
        composed or decomposed. White space around `text` is ignored; a blank
        `text` raises ValueError.
        """
        needle = _fold(text.strip())
        if not needle:
            raise ValueError("nothing to find: the text is blank")
        return [item for item in self.items() if needle in _fold(item.name)]
