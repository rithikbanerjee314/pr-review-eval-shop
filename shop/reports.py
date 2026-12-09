"""Back-office reports."""

import subprocess

from . import inventory


def compress_report(path):
    """Compress a report file with gzip, keeping the original."""
    subprocess.run(["gzip", "-k", str(path)], check=True)


def low_stock_names(conn, threshold=5):
    """Names of products with `threshold` or fewer units in stock."""
    return [
        p["name"]
        for p in inventory.list_products(conn, page_size=1000)
        if p["stock"] <= threshold
    ]
