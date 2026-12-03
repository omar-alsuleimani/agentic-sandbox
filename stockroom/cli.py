"""The command line: python3 -m stockroom --file FILE COMMAND ..."""
import argparse
import sys

from . import report, store
from .model import InsufficientStock, UnknownItem

OK, FAILED, USAGE = 0, 1, 2


def parser():
    top = argparse.ArgumentParser(prog="stockroom", description="Keep stock in a JSON file.")
    top.add_argument("--file", default="stock.json", help="the stock file (default: stock.json)")
    commands = top.add_subparsers(dest="command", required=True, metavar="COMMAND")
    add = commands.add_parser("add", help="add a quantity of an item, creating the item if needed")
    add.add_argument("sku")
    add.add_argument("name")
    add.add_argument("quantity")
    remove = commands.add_parser("remove", help="take a quantity of an item out of stock")
    remove.add_argument("sku")
    remove.add_argument("quantity")
    commands.add_parser("list", help="print every item as SKU, quantity and name, separated by tabs")
    commands.add_parser("report", help="print the stock report")
    return top


def whole(text):
    """`text` as an int; anything else is left as it is for the model to refuse."""
    try:
        return int(text)
    except ValueError:
        return text


def quantity_last(argv):
    """`argv` with `--` before a final quantity that starts with `-`, so it is never taken for an option."""
    argv = list(argv)
    i = 0
    while i < len(argv) and argv[i].startswith("-") and argv[i] != "--":
        # the only top-level option that takes a separate value is --file (or an abbreviation of it)
        i += 2 if len(argv[i]) > 2 and "--file".startswith(argv[i]) else 1
    if i < len(argv) and argv[i] in ("add", "remove") and len(argv) - i == (4 if argv[i] == "add" else 3):
        if argv[-1].startswith("-") and argv[-1] not in ("-h", "--help") and "--" not in argv[i:]:
            argv.insert(len(argv) - 1, "--")
    return argv


def main(argv=None, out=None, err=None):
    """Run one command. Returns the exit status: 0 done, 1 the command failed, 2 it was not understood."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        args = parser().parse_args(quantity_last(sys.argv[1:] if argv is None else argv))
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else USAGE
    stock = store.load(args.file)
    try:
        if args.command == "add":
            stock.add(args.sku, args.name, whole(args.quantity))
            store.save(stock, args.file)
        elif args.command == "remove":
            stock.remove(args.sku, whole(args.quantity))
            store.save(stock, args.file)
        elif args.command == "list":
            for item in stock.items():
                out.write(f"{item.sku}\t{item.quantity}\t{item.name}\n")
        elif args.command == "report":
            out.write(report.render(stock))
    except UnknownItem as exc:
        err.write(f"stockroom: no item with SKU {exc.args[0]}\n")
        return FAILED
    except (InsufficientStock, ValueError) as exc:
        err.write(f"stockroom: {exc}\n")
        return FAILED
    return OK
