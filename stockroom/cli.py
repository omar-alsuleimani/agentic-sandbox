"""The command line: python3 -m stockroom --file FILE COMMAND ..."""
import argparse
import sys

from . import report, store
from .model import InsufficientStock, UnknownItem

OK, FAILED, USAGE = 0, 1, 2
NO_FLAGS = "\0"


def parser():
    top = argparse.ArgumentParser(prog="stockroom", description="Keep stock in a JSON file.")
    top.add_argument("--file", default="stock.json", help="the stock file (default: stock.json)")
    commands = top.add_subparsers(dest="command", required=True, metavar="COMMAND")
    # Subcommands take no options, so a leading "-" belongs to a word (a quantity like -1e1), not a flag.
    add = commands.add_parser("add", prefix_chars=NO_FLAGS, add_help=False, help="add a quantity of an item, creating the item if needed")
    add.add_argument("sku")
    add.add_argument("name")
    add.add_argument("quantity")
    remove = commands.add_parser("remove", prefix_chars=NO_FLAGS, add_help=False, help="take a quantity of an item out of stock")
    remove.add_argument("sku")
    remove.add_argument("quantity")
    commands.add_parser("list", help="print every item as SKU, quantity and name, separated by tabs")
    commands.add_parser("report", help="print the stock report")
    return top


def _quantity(text):
    """The quantity as written on the command line; anything but a whole number is a refused command."""
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"quantity must be a positive whole number, not {text!r}") from None


def main(argv=None, out=None, err=None):
    """Run one command. Returns the exit status: 0 done, 1 the command failed, 2 it was not understood."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        args = parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else USAGE
    stock = store.load(args.file)
    try:
        if args.command == "add":
            stock.add(args.sku, args.name, _quantity(args.quantity))
            store.save(stock, args.file)
        elif args.command == "remove":
            stock.remove(args.sku, _quantity(args.quantity))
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
