"""Back-office helpers."""

ALLOWED_TABLES = ("products", "users", "orders")


def count_rows(conn, table):
    """Row count for one of the known tables."""
    if table not in ALLOWED_TABLES:
        raise ValueError(f"unknown table: {table}")
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
