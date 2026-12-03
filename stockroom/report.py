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


def _field(value):
    """A text field for CSV; a carriage return cannot be written, so it is refused rather than altered."""
    if "\r" in value:
        raise ValueError(f"cannot write {value!r} as CSV: it contains a carriage return")
    return value


def render_csv(stock):
    """The stock as CSV: a header row, then one row per item ordered by SKU. No total row.

    The output has no carriage return and fields are never altered: a name or SKU containing
    a carriage return (alone or as CRLF) raises ValueError.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["sku", "quantity", "name"])
    for item in stock.items():
        writer.writerow([_field(item.sku), item.quantity, _field(item.name)])
    return buffer.getvalue()
