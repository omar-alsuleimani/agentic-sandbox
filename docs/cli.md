# Command reference

    python3 -m stockroom [--file FILE] COMMAND ...

`--file FILE` names the stock file. The default is `stock.json` in the current directory. A file that does not exist is an empty stock.

Exit status: 0 when the command was done, 1 when it failed (the reason is printed on standard error), 2 when the command line was not understood.

## Commands

| Command | What it does |
| --- | --- |
| `add SKU NAME QUANTITY` | Adds a quantity of an item. A new SKU creates the item; a known SKU keeps its name. |
| `list` | Prints every item as SKU, quantity and name, separated by tabs, ordered by SKU. |
| `remove SKU QUANTITY` | Takes a quantity of an item out of stock. |
| `report` | Prints the stock report: one line per item, then a total line. |

## Options

| Command | Option | What it does |
| --- | --- | --- |
| every command | `--file FILE` | The stock file to read and write. |
| `report` | `--low N` | Only lists items with a quantity of `N` or less; `N` is a whole number, zero or more, anything else is a usage error. The total line then sums the listed items and reads `<listed> of <all> item(s)`. |
| `report` | `--low N` | Only lists items with a quantity of `N` or less; `N` is a whole number, zero or more, anything else is a usage error. The total line then sums the listed items and reads `<listed> of <all> item(s)`. |
