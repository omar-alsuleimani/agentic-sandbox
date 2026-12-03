"""Reading and writing a stock file."""
import json
import os
import secrets
import stat

from .model import Item, Stock

VERSION = 1


def load(path):
    """The stock in the file at `path`; an empty stock when there is no such file."""
    try:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return Stock()
    if data.get("version") != VERSION:
        raise ValueError(f"unsupported stock file version: {data.get('version')!r}")
    return Stock(Item(row["sku"], row["name"], row["quantity"]) for row in data["items"])


def save(stock, path):
    """Write `stock` to the file at `path`."""
    data = {"version": VERSION,
            "items": [{"sku": item.sku, "name": item.name, "quantity": item.quantity} for item in stock.items()]}
    # Save through a symbolic link into the file it points to.
    path = os.path.realpath(path)
    directory = os.path.dirname(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
        # Private while being written; the final mode is applied before the replace.
        create_mode = 0o600
    except FileNotFoundError:
        # A new file gets what open(path, "w") would give: 0666 under the umask,
        # which the kernel applies, so the process umask is never touched.
        mode = None
        create_mode = 0o666
    while True:
        temp = os.path.join(directory, f".stock-{secrets.token_hex(4)}.tmp")
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, create_mode)
            break
        except FileExistsError:
            continue
    try:
        try:
            stream = os.fdopen(fd, "w", encoding="utf-8")
        except BaseException:
            os.close(fd)
            raise
        with stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            if mode is not None:
                os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
        raise
