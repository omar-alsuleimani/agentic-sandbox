"""Items and the stock that holds them."""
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

    def rename(self, old, new):
        """Give the item with SKU `old` the SKU `new`. Renaming to its own SKU changes nothing."""
        item = self.get(old)
        if type(new) is not str or not new.strip():
            raise ValueError(f"SKU must not be empty or only white space, not {new!r}")
        if new == old:
            return item
        if new in self._items:
            raise ValueError(f"an item with SKU {new} already exists")
        del self._items[old]
        item.sku = new
        self._items[new] = item
        return item
