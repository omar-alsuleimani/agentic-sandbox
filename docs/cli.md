# Command reference

    python3 -m stockroom [--file FILE] COMMAND ...

`--file FILE` names the stock file. The default is `stock.json` in the current directory. A file that does not exist is an empty stock.

Exit status: 0 when the command was done, 1 when it failed (the reason is printed on standard error), 2 when the command line was not understood.

## Commands

| Command | What it does |
| --- | --- |
| `add SKU NAME QUANTITY` | Adds a quantity of an item. A new SKU creates the item; a known SKU keeps its name. |
| `find TEXT` | Prints the items whose name contains `TEXT` in the format of `list`, ordered by SKU. Case is ignored in every script (`STRASSE` finds `Straße`), and a character matches whether it is written as one code point or as a letter followed by a combining mark. White space around `TEXT` is ignored. Nothing is printed when nothing matches, and the status is still 0. A blank `TEXT` fails with status 1. |
| `list` | Prints every item as SKU, quantity and name, separated by tabs, ordered by SKU. |
| `remove SKU QUANTITY` | Takes a quantity of an item out of stock. |
| `report` | Prints the stock report: one line per item, then a total line. |

## Options

| Command | Option | What it does |
| --- | --- | --- |
| every command | `--file FILE` | The stock file to read and write. |
