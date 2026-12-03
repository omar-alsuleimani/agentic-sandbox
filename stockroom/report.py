"""The stock report."""


def render(stock):
    """The report as text: one line per item ordered by SKU, then a total line."""
    items = stock.items()
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {len(items)} item(s)")
    return "\n".join(lines) + "\n"
