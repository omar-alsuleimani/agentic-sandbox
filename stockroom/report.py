"""The stock report."""


def render(stock, low=None):
    """The report as text: one line per item ordered by SKU, then a total line.

    With `low`, only the items holding at most that quantity are listed, and the total line
    says how many of all the items that is."""
    items = all_items = stock.items()
    if low is not None:
        items = [item for item in all_items if item.quantity <= low]
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {len(items)}{'' if low is None else f' of {len(all_items)}'} item(s)")
    return "\n".join(lines) + "\n"
