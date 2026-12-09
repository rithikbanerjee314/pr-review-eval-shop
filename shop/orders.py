"""Order placement, lookup and refunds."""

from datetime import datetime, timedelta, timezone

from . import inventory

REFUND_WINDOW_DAYS = 30


def create_order(conn, user_id, product_id, quantity, now=None):
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    product = inventory.get_product(conn, product_id)
    if product is None:
        raise KeyError(product_id)
    inventory.adjust_stock(conn, product_id, -quantity)
    total = product["price_cents"] * quantity
    now = now or datetime.now(timezone.utc)
    cur = conn.execute(
        "INSERT INTO orders (user_id, product_id, quantity, total_cents, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, product_id, quantity, total, now.isoformat()),
    )
    conn.commit()
    return cur.lastrowid


def get_order(conn, order_id, user_id):
    """Return the order if it belongs to `user_id`, otherwise None."""
    row = conn.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?", (order_id, user_id)
    ).fetchone()
    return dict(row) if row else None


def order_history(conn, user_id):
    rows = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id", (user_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def order_summaries(conn, user_id):
    """One row per order with the product name, for the account page."""
    summaries = []
    for order in order_history(conn, user_id):
        product = inventory.get_product(conn, order["product_id"])
        summaries.append(
            {
                "id": order["id"],
                "name": product["name"],
                "quantity": order["quantity"],
                "total_cents": order["total_cents"],
            }
        )
    return summaries


def can_refund(order, now=None):
    """Refunds are allowed up to and including the 30th day after the order."""
    now = now or datetime.now(timezone.utc)
    placed = datetime.fromisoformat(order["created_at"])
    return not order["refunded"] and now - placed <= timedelta(days=REFUND_WINDOW_DAYS)


def refund_order(conn, order_id, user_id, now=None):
    """Refund an order and return the amount in cents."""
    order = get_order(conn, order_id, user_id)
    if order is None:
        raise KeyError(order_id)
    if not can_refund(order, now):
        raise ValueError("order is not refundable")
    conn.execute("UPDATE orders SET refunded = 1 WHERE id = ?", (order_id,))
    inventory.adjust_stock(conn, order["product_id"], order["quantity"])
    conn.commit()
    return order["total_cents"]
