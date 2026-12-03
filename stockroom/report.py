"""The stock report."""
import csv
import io


def render(stock):
    """The report as text: one line per item ordered by SKU, then a total line."""
    items = stock.items()
    width = max([len(item.sku) for item in items] + [len("TOTAL")])
    lines = [f"{'SKU':<{width}}  {'QTY':>6}  NAME"]
    for item in items:
        lines.append(f"{item.sku:<{width}}  {item.quantity:>6}  {item.name}")
    lines.append(f"{'TOTAL':<{width}}  {sum(item.quantity for item in items):>6}  {len(items)} item(s)")
    return "\n".join(lines) + "\n"


def render_csv(stock):
    """The stock as CSV: a header row, then one row per item ordered by SKU. Rows end with a line feed.

    The only line terminator is a line feed. A carriage return inside a name or SKU is kept (quoted),
    so every field reads back unchanged with csv.reader.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["sku", "quantity", "name"])
    for item in stock.items():
        writer.writerow([item.sku, item.quantity, item.name])
    return buffer.getvalue()
