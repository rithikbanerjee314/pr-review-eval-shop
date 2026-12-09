"""Invoice file access."""

from pathlib import Path


class InvalidPath(ValueError):
    pass


def read_invoice(base_dir, name):
    """Read an invoice stored directly under `base_dir`."""
    base = Path(base_dir).resolve()
    target = (base / name).resolve()
    if target.parent != base:
        raise InvalidPath(name)
    return target.read_text()
