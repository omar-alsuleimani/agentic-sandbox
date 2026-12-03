"""The command line: python3 -m stockroom --file FILE COMMAND ..."""
import argparse
import re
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


def whole_number(text):
    """A quantity argument as an int; anything else is refused like any other bad quantity."""
    if not re.fullmatch(r"[+-]?[0-9]+", text):
        raise ValueError(f"quantity must be a positive whole number, not {text!r}")
    return int(text)


def operands_after_command(argv):
    """`argv` with "--" after the command word of add and remove.

    Everything after it is an operand, so a quantity that starts with a dash is
    refused by the command like any other bad quantity, not taken for an option.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    i = 0
    while i < len(argv):
        word = argv[i]
        if word == "--file":
            i += 2
        elif word.startswith("--f") and "--file".startswith(word.split("=")[0]):
            i += 1 if "=" in word else 2
        elif word in ("add", "remove"):
            if not {"-h", "--help"} & set(argv[i + 1:]):
                argv.insert(i + 1, "--")
            break
        else:
            break
    return argv


def main(argv=None, out=None, err=None):
    """Run one command. Returns the exit status: 0 done, 1 the command failed, 2 it was not understood."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        args = parser().parse_args(operands_after_command(argv))
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else USAGE
    stock = store.load(args.file)
    try:
        if args.command == "add":
            stock.add(args.sku, args.name, whole_number(args.quantity))
            store.save(stock, args.file)
        elif args.command == "remove":
            stock.remove(args.sku, whole_number(args.quantity))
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
