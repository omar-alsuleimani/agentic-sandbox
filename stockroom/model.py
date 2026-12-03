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
    """Canonical caseless form: equal for texts that differ only in case or in composition."""
    nfd = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFD", nfd.casefold())


def _clusters(text):
    """A folded text as (base, marks) pairs: a character and the combining marks that follow it.

    Marks at the very start of the text belong to an empty base.
    """
    clusters = []
    for char in text:
        if unicodedata.combining(char):
            if not clusters:
                clusters.append(("", []))
            clusters[-1][1].append(char)
        else:
            clusters.append((char, []))
    return clusters


def _by_class(marks):
    """The marks grouped by combining class. Only marks of one class keep their order under normalization."""
    groups = {}
    for mark in marks:
        groups.setdefault(unicodedata.combining(mark), []).append(mark)
    return groups


def _marks_match(hay, pat, where):
    """Whether some canonically equivalent order of the marks `hay` holds the marks `pat`
    at its start ("start"), at its end ("end"), anywhere in one piece ("inside"),
    or is exactly `pat` ("all")."""
    if where == "all":
        return hay == pat
    held = _by_class(hay)
    for kind, wanted in _by_class(pat).items():
        have = held.get(kind, [])
        if where == "start":
            found = have[:len(wanted)] == wanted
        elif where == "end":
            found = len(have) >= len(wanted) and have[len(have) - len(wanted):] == wanted
        else:
            found = any(have[i:i + len(wanted)] == wanted for i in range(len(have) - len(wanted) + 1))
        if not found:
            return False
    return True


def _contains(haystack, needle):
    """Whether the folded `needle` occurs in the folded `haystack`, up to canonical equivalence.

    Marks of different combining classes may be reordered, so the first and the last
    character of the needle are matched on the marks they carry, in whatever order
    the haystack can be written, not on the haystack's whole run of marks.
    """
    hay, pat = _clusters(haystack), _clusters(needle)
    last = len(pat) - 1
    for begin in range(len(hay) - last):
        for i, (base, marks) in enumerate(pat):
            hay_base, hay_marks = hay[begin + i]
            if base and base != hay_base:
                break
            if i == 0 and i == last:
                where = "start" if base else "inside"
            elif i == last:
                where = "start"
            elif i == 0:
                where = "all" if base else "end"
            else:
                where = "all"
            if not _marks_match(hay_marks, marks, where):
                break
        else:
            return True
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
        """The items whose name contains `text`, ordered by SKU.

        Case and composition are ignored; surrounding white space in `text` is dropped.
        """
        needle = _fold(text.strip())
        if not needle:
            raise ValueError("search text must not be blank")
        return [item for item in self.items() if _contains(_fold(item.name), needle)]

    def remove(self, sku, quantity):
        """Take `quantity` of an item out of stock."""
        item = self.get(sku)
        item.quantity -= quantity
        return item
