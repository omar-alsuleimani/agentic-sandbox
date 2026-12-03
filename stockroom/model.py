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


def _check_quantity(quantity):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError(f"quantity must be a whole number greater than zero, not {quantity!r}")


def _fold(text):
    """`text` in a form that is equal for equal text whatever the case or the composition of its characters."""
    nfd = unicodedata.normalize
    return nfd("NFC", nfd("NFD", nfd("NFD", text).casefold()).casefold())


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

    def find(self, text):
        """The items whose name contains `text`, ordered by SKU. Case, composition and surrounding white space are ignored."""
        needle = _fold(text.strip())
        if not needle:
            raise ValueError("text to find must not be empty")
        return [item for item in self.items() if needle in _fold(item.name)]

    def get(self, sku):
        try:
            return self._items[sku]
        except KeyError:
            raise UnknownItem(sku) from None

    def add(self, sku, name, quantity):
        """Add `quantity` of an item. A new SKU creates the item; a known one keeps its name."""
        _check_quantity(quantity)
        if sku in self._items:
            self._items[sku].quantity += quantity
        else:
            self._items[sku] = Item(sku, name, quantity)
        return self._items[sku]

    def remove(self, sku, quantity):
        """Take `quantity` of an item out of stock, never more than is there."""
        _check_quantity(quantity)
        item = self.get(sku)
        if quantity > item.quantity:
            raise InsufficientStock(f"only {item.quantity} of {sku} in stock, cannot remove {quantity}")
        item.quantity -= quantity
        return item
