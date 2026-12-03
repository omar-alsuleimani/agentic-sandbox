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
| `report` | `--format FORMAT` | `text` (the default) prints the aligned report with a total line. `csv` prints the header `sku,quantity,name` and one row per item ordered by SKU, with no total row; fields are quoted as Python's `csv` module quotes them and every row ends with a line feed (`\n`), written as a single byte on every platform. The output never contains a carriage return: fields are never altered, so a name or SKU containing a carriage return (alone or as CRLF) cannot be written: the command prints an error and exits with status 1. Any other format is a usage error (exit status 2). |
