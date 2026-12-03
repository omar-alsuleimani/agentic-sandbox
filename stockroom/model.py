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
    """A folded text as (base, marks) pairs: a character and the combining marks that follow it."""
    clusters = []
    for char in text:
        if clusters and unicodedata.combining(char):
            clusters[-1][1].append(char)
        else:
            clusters.append((char, []))
    if text and unicodedata.combining(text[0]):
        clusters[0] = ("", clusters[0][1])
    return clusters


def _is_subsequence(part, whole):
    marks = iter(whole)
    return all(mark in marks for mark in part)


def _contains(haystack, needle):
    """Whether the folded `needle` occurs in the folded `haystack`.

    Canonical reordering of combining marks can put marks between those of the needle,
    so the first and last characters of the needle match on the marks they carry, not on
    the whole run of marks in the haystack.
    """
    hay, pat = _clusters(haystack), _clusters(needle)
    for start in range(len(hay) - len(pat) + 1):
        window = hay[start:start + len(pat)]
        if all(_cluster_matches(h, p, first=i == 0, last=i == len(pat) - 1)
               for i, (h, p) in enumerate(zip(window, pat))):
            return True
    return False


def _cluster_matches(hay, pat, first, last):
    if pat[0] and hay[0] != pat[0]:
        return False
    if last:
        return _is_subsequence(pat[1], hay[1])
    if first and not pat[0]:
        return hay[1][len(hay[1]) - len(pat[1]):] == pat[1]
    return hay[1] == pat[1]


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
