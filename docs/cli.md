# Command reference

    python3 -m stockroom [--file FILE] COMMAND ...

`--file FILE` names the stock file. The default is `stock.json` in the current directory. A file that does not exist is an empty stock.

Exit status: 0 when the command was done, 1 when it failed (the reason is printed on standard error), 2 when the command line was not understood.

## Commands

| Command | What it does |
| --- | --- |
| `add SKU NAME QUANTITY` | Adds a quantity of an item. A new SKU creates the item; a known SKU keeps its name. The quantity must be a whole number greater than zero. |
| `find TEXT` | Prints the items whose name contains `TEXT` in the format of `list`, ordered by SKU; prints nothing and still ends with status 0 when none match. Case, and whether a character is one code point or a letter plus combining mark, make no difference (`STRASSE` finds `Straße`). White space around `TEXT` is ignored; a blank `TEXT` fails with status 1. |
| `list` | Prints every item as SKU, quantity and name, separated by tabs, ordered by SKU. |
| `remove SKU QUANTITY` | Takes a quantity of an item out of stock. The quantity must be a whole number greater than zero and no more than the item has. |
| `report` | Prints the stock report: one line per item, then a total line. |

## Options

| Command | Option | What it does |
| --- | --- | --- |
| every command | `--file FILE` | The stock file to read and write. |
