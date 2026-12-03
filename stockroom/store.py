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
    # A symbolic link is followed, as open(path, "w") would: the target is replaced, not the link.
    path = os.path.realpath(path)
    directory = os.path.dirname(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    # 0o666 lets the umask decide the permissions of a new file, as open(path, "w") does.
    while True:
        temp = os.path.join(directory, f".{os.path.basename(path)}.{secrets.token_hex(6)}.tmp")
        try:
            descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
            break
        except FileExistsError:
            continue
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            if mode is not None:
                os.fchmod(stream.fileno(), mode)
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
        raise
