"""The stock report."""
import csv
import io


def render_csv(stock):
    """The stock as CSV: a header row, then one row per item ordered by SKU. Rows end with a line feed.

    A carriage return cannot be both written and absent, and changing it would corrupt the value, so a SKU or
    name containing one is refused with a ValueError.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["sku", "quantity", "name"])
    for item in stock.items():
        for field in (item.sku, item.name):
            if "\r" in field:
                raise ValueError(f"item {item.sku!r} has a carriage return, which CSV output cannot carry")
        writer.writerow([item.sku, item.quantity, item.name])
    return buffer.getvalue()


def render(stock):
    """The report as text: one line per item ordered by SKU, then a total line."""
    items = stock.items()
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {len(items)} item(s)")
    return "\n".join(lines) + "\n"
