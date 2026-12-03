"""Reading and writing a stock file."""
import errno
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


def _follow_links(path):
    """`path` with symbolic links in its last component followed.

    The path is otherwise left as it is, so the file system alone decides what
    "..", a trailing slash or a component that is not a directory mean.
    """
    for _ in range(40):
        if not os.path.islink(path):
            return path
        path = os.path.join(os.path.dirname(path), os.readlink(path))
    raise OSError(errno.ELOOP, os.strerror(errno.ELOOP), path)


def save(stock, path):
    """Write `stock` to the file at `path`, or at the file a symbolic link at `path` leads to."""
    path = _follow_links(path)
    data = {"version": VERSION,
            "items": [{"sku": item.sku, "name": item.name, "quantity": item.quantity} for item in stock.items()]}
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    directory = os.path.dirname(path)
    while True:
        tmp = os.path.join(directory, f".{os.path.basename(path)}.{secrets.token_hex(6)}.tmp")
        try:
            # 0o666 lets the umask decide the permissions, as open(path, "w") does.
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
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
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
