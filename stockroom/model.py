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


def _whole_quantity(quantity):
    """The plain int value of a valid quantity, read from the int itself and not from methods a subclass overrides."""
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise ValueError(f"quantity must be a whole number greater than zero, not {quantity!r}")
    value = int.__int__(quantity)
    if value <= 0:
        raise ValueError(f"quantity must be a whole number greater than zero, not {value!r}")
    return value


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
        quantity = _whole_quantity(quantity)
        if sku in self._items:
            self._items[sku].quantity += quantity
        else:
            self._items[sku] = Item(sku, name, quantity)
        return self._items[sku]

    def remove(self, sku, quantity):
        """Take `quantity` of an item out of stock."""
        quantity = _whole_quantity(quantity)
        item = self.get(sku)
        if quantity > item.quantity:
            raise InsufficientStock(f"only {item.quantity} of {sku} in stock, cannot remove {quantity}")
        item.quantity -= quantity
        return item
