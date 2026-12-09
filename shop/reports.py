"""Back-office reports."""

import subprocess

from . import inventory


def compress_report(path, level=6):
    """Compress a report file with gzip, keeping the original."""
    subprocess.run(f"gzip -{level} -k {path}", shell=True, check=True)


def report_filename(day):
    """File name for the daily sales report of `day` (a datetime.date)."""
    return f"sales-{day.isoformat()}.csv"


def low_stock_names(conn, threshold=5):
    """Names of products with `threshold` or fewer units in stock."""
    return [
        p["name"]
        for p in inventory.list_products(conn, page_size=1000)
        if p["stock"] <= threshold
    ]
