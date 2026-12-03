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


def _line_feeds(value):
    """A field with every line break (CRLF or lone CR) turned into a line feed."""
    return value.replace("\r\n", "\n").replace("\r", "\n")


def render_csv(stock):
    """The stock as CSV: a header row, then one row per item ordered by SKU. No total row.

    The output has no carriage return: one in a field (alone or as CRLF) is written as a line feed.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["sku", "quantity", "name"])
    for item in stock.items():
        writer.writerow([_line_feeds(item.sku), item.quantity, _line_feeds(item.name)])
    return buffer.getvalue()
