"""The stock report."""


def render(stock, low=None):
    """The report as text: one line per item ordered by SKU, then a total line.

    With `low`, only the items holding `low` or fewer are listed, and the total line says how many of all.
    """
    items = stock.items()
    count = f"{len(items)} item(s)"
    if low is not None:
        items = [item for item in items if item.quantity <= low]
        count = f"{len(items)} of {len(stock.items())} item(s)"
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {count}")
    return "\n".join(lines) + "\n"
