"""The stock report."""


def render(stock, low=None):
    """The report as text: one line per item ordered by SKU, then a total line.

    With `low`, only the items holding `low` or fewer are listed, and the total line says how many of all.
    """
    everything = stock.items()
    items = everything if low is None else [item for item in everything if item.quantity <= low]
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    count = f"{len(items)} item(s)" if low is None else f"{len(items)} of {len(everything)} item(s)"
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {count}")
    return "\n".join(lines) + "\n"
