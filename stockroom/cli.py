"""The command line: python3 -m stockroom --file FILE COMMAND ..."""
import argparse
import sys

from . import report, store
from .model import InsufficientStock, UnknownItem

OK, FAILED, USAGE = 0, 1, 2


def whole_number(text):
    try:
        number = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number: {text!r}")
    if number < 0:
        raise argparse.ArgumentTypeError(f"must be zero or more: {text!r}")
    return number


def parser():
    top = argparse.ArgumentParser(prog="stockroom", description="Keep stock in a JSON file.")
    top.add_argument("--file", default="stock.json", help="the stock file (default: stock.json)")
    commands = top.add_subparsers(dest="command", required=True, metavar="COMMAND")
    add = commands.add_parser("add", help="add a quantity of an item, creating the item if needed")
    add.add_argument("sku")
    add.add_argument("name")
    add.add_argument("quantity", type=int)
    remove = commands.add_parser("remove", help="take a quantity of an item out of stock")
    remove.add_argument("sku")
    remove.add_argument("quantity", type=int)
    commands.add_parser("list", help="print every item as SKU, quantity and name, separated by tabs")
    report_cmd = commands.add_parser("report", help="print the stock report")
    report_cmd.add_argument("--low", type=whole_number, metavar="N",
                            help="only list items with a quantity of N or less")
    return top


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
            stock.add(args.sku, args.name, args.quantity)
            store.save(stock, args.file)
        elif args.command == "remove":
            stock.remove(args.sku, args.quantity)
            store.save(stock, args.file)
        elif args.command == "list":
            for item in stock.items():
                out.write(f"{item.sku}\t{item.quantity}\t{item.name}\n")
        elif args.command == "report":
            out.write(report.render(stock, low=args.low))
    except UnknownItem as exc:
        err.write(f"stockroom: no item with SKU {exc.args[0]}\n")
        return FAILED
    except (InsufficientStock, ValueError) as exc:
        err.write(f"stockroom: {exc}\n")
        return FAILED
    return OK
