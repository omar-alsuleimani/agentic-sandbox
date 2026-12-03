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
    # Write through symbolic links: the target is replaced, the link stays.
    path = os.path.realpath(path)
    directory = os.path.dirname(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    # An existing file's content must never be readable more widely than it is now,
    # so its temporary copy starts private; a new file gets what open(path, "w") gives.
    create_mode = 0o666 if mode is None else 0o600
    while True:
        temp = os.path.join(directory, f".{os.path.basename(path)}.{secrets.token_hex(6)}.tmp")
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, create_mode)
            break
        except FileExistsError:
            continue
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            if mode is not None:
                os.chmod(temp, mode)
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            if mode is not None:
                # Writing clears setuid and setgid bits; put the original mode back.
                os.chmod(temp, mode)
            os.fsync(stream.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
        raise
