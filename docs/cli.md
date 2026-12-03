# Command reference

    python3 -m stockroom [--file FILE] COMMAND ...

`--file FILE` names the stock file. The default is `stock.json` in the current directory. A file that does not exist is an empty stock.

Exit status: 0 when the command was done, 1 when it failed (the reason is printed on standard error), 2 when the command line was not understood.

## Commands

| Command | What it does |
| --- | --- |
| `add SKU NAME QUANTITY` | Adds a quantity of an item. A new SKU creates the item; a known SKU keeps its name. The quantity must be a whole number greater than zero. |
| `list` | Prints every item as SKU, quantity and name, separated by tabs, ordered by SKU. |
| `remove SKU QUANTITY` | Takes a quantity of an item out of stock. The quantity must be a whole number greater than zero and no more than the item has. |
| `rename OLD NEW` | Gives the item with SKU `OLD` the SKU `NEW`; its name and quantity are kept. Fails when no item has the SKU `OLD`, when another item already has the SKU `NEW`, or when `NEW` is empty or only white space; the stock file is then left as it was. Renaming an item to the SKU it already has is allowed and changes nothing. |
| `report` | Prints the stock report: one line per item, then a total line. |

## Options

| Command | Option | What it does |
| --- | --- | --- |
| every command | `--file FILE` | The stock file to read and write. |
