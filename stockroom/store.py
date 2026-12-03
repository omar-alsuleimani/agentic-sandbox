"""Reading and writing a stock file."""
import json
import os
import secrets
import stat

from .model import Item, Stock

VERSION = 1
UNLINK_ATTEMPTS = 3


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
    # Write through links, as open(path, "w") does: replace the file they lead to, not the link.
    path = os.path.realpath(path)
    directory, name = os.path.split(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    while True:
        temp = os.path.join(directory, f".{name}.{secrets.token_hex(4)}.tmp")
        try:
            # A new file gets what open(path, "w") would give it (0o666 less the umask). Content
            # that replaces an existing file is created with at most that file's mode (the umask
            # may only take bits away) and gets exactly that mode below.
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666 if mode is None else mode)
            break
        except FileExistsError:
            continue
    try:
        with open(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            if mode is not None:
                os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(temp, path)
    except BaseException as error:
        _discard(temp, error)
        raise


def _discard(temp, error):
    """Remove the temporary file `temp`, retrying a refused removal a few times.

    The operating system may keep refusing; the error being handled stays the one reported,
    with a note saying which file is left behind.
    """
    for attempt in range(UNLINK_ATTEMPTS):
        try:
            os.unlink(temp)
            return
        except FileNotFoundError:
            return
        except OSError as refused:
            last = refused
    error.add_note(f"could not remove temporary file {temp}: {last}")
