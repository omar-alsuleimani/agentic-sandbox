"""Reading and writing a stock file."""
import errno
import json
import os
import secrets
import stat

from .model import Item, Stock

VERSION = 1
_MAX_LINKS = 40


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
    # Like open(path, "w"), write through symbolic links (chains, relative and dangling ones too).
    # Resolve links one at a time without normalizing the path, so the operating system
    # still traverses every component (a missing one before ".." is an error, as for open()).
    for _ in range(_MAX_LINKS):
        try:
            target = os.readlink(path)
        except FileNotFoundError:
            break
        except OSError as error:
            if error.errno == errno.EINVAL:  # not a link
                break
            raise
        path = os.path.join(os.path.dirname(path), target)
    else:
        raise OSError(errno.ELOOP, os.strerror(errno.ELOOP), path)
    directory = os.path.dirname(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    # Like open(path, "w"): mode 0o666 minus the umask.
    while True:
        temp = os.path.join(directory, f".{os.path.basename(path)}.{secrets.token_hex(6)}.tmp")
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
            break
        except FileExistsError:
            continue
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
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
