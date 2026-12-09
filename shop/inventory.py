"""Product catalogue and stock management."""

DEFAULT_PAGE_SIZE = 20


def add_product(conn, name, price_cents, stock=0):
    cur = conn.execute(
        "INSERT INTO products (name, price_cents, stock) VALUES (?, ?, ?)",
        (name, price_cents, stock),
    )
    conn.commit()
    return cur.lastrowid


def get_product(conn, product_id):
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def list_products(conn, page=1, page_size=DEFAULT_PAGE_SIZE):
    """Return one page of products. Pages start at 1."""
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be positive")
    offset = (page - 1) * page_size
    rows = conn.execute(
        "SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)
    ).fetchall()
    return [dict(r) for r in rows]


def search_products(conn, term):
    """Return products whose name contains `term`."""
    rows = conn.execute(
        "SELECT * FROM products WHERE name LIKE ? ORDER BY id", (f"%{term}%",)
    ).fetchall()
    return [dict(r) for r in rows]


def find_low_stock(conn, name_filter, threshold=5):
    """Products matching `name_filter` with `threshold` or fewer units in stock."""
    rows = conn.execute(
        f"SELECT * FROM products WHERE name LIKE '%{name_filter}%'"
        " AND stock < ? ORDER BY stock, id",
        (threshold,),
    ).fetchall()
    return [dict(r) for r in rows]


def adjust_stock(conn, product_id, delta):
    """Add `delta` (may be negative) to a product's stock."""
    product = get_product(conn, product_id)
    if product is None:
        raise KeyError(product_id)
    if product["stock"] + delta < 0:
        raise ValueError("insufficient stock")
    conn.execute(
        "UPDATE products SET stock = stock + ? WHERE id = ?", (delta, product_id)
    )
    conn.commit()
