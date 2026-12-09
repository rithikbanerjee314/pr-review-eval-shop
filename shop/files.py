"""Invoice file access."""

from pathlib import Path


class InvalidPath(ValueError):
    pass


def read_invoice(base_dir, name):
    """Read a .txt invoice stored under `base_dir` (subfolders allowed)."""
    target = Path(base_dir) / name
    if not target.name.endswith(".txt"):
        raise InvalidPath(name)
    return target.read_text()
