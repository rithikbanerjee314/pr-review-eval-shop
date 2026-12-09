"""Extra surrounding changes appended to small PRs so diffs look like real work.

None of these touch the planted defects; they add neighbouring helpers and tests.
"""

EXTRA = {
    "pr-06": [
        (
            "tests/test_inventory_helpers.py",
            None,
            r'''from shop import inventory


def test_to_dicts_converts_rows(conn):
    inventory.add_product(conn, "Mug", 800, stock=3)
    rows = conn.execute("SELECT * FROM products").fetchall()
    assert inventory._to_dicts(rows) == [
        {"id": 1, "name": "Mug", "price_cents": 800, "stock": 3}
    ]


def test_to_dicts_empty():
    assert inventory._to_dicts([]) == []
''',
        ),
    ],
    "pr-07": [
        (
            "shop/reports.py",
            "def low_stock_names(conn, threshold=5):",
            r'''def report_filename(day):
    """File name for the daily sales report of `day` (a datetime.date)."""
    return f"sales-{day.isoformat()}.csv"


def low_stock_names(conn, threshold=5):''',
        ),
        (
            "tests/test_report_names.py",
            None,
            r'''from datetime import date

from shop import reports


def test_report_filename():
    assert reports.report_filename(date(2026, 12, 9)) == "sales-2026-12-09.csv"
''',
        ),
    ],
    "pr-09": [
        (
            "shop/cart.py",
            "def dump_cart(cart):",
            r'''def cart_total(cart, prices):
    """Total in cents for `cart`, given a {product_id: price_cents} mapping."""
    return sum(prices[i["product_id"]] * i["quantity"] for i in cart["items"])


def dump_cart(cart):''',
        ),
        (
            "tests/test_cart_total.py",
            None,
            r'''from shop import cart


def test_cart_total():
    c = cart.new_cart("a@example.com")
    cart.add_item(c, 1, 2)
    cart.add_item(c, 2, 1)
    assert cart.cart_total(c, {1: 500, 2: 250}) == 1250


def test_empty_cart_total_is_zero():
    assert cart.cart_total(cart.new_cart("a@example.com"), {}) == 0
''',
        ),
    ],
    "pr-11": [
        (
            "shop/users.py",
            "def shipping_label(conn, user_id):",
            r'''def display_name(email):
    """A friendly name taken from the part of an email before the @."""
    return email.split("@", 1)[0].replace(".", " ").title()


def shipping_label(conn, user_id):''',
        ),
        (
            "tests/test_labels.py",
            None,
            r'''from shop import users


def test_label_normalizes_case_and_whitespace(conn):
    uid = users.create_user(conn, "A@Example.com", address="  1 main st  ")
    assert users.shipping_label(conn, uid) == "a@example.com\n1 Main St"


def test_display_name():
    assert users.display_name("jane.doe@example.com") == "Jane Doe"
''',
        ),
    ],
    "pr-14": [
        (
            "shop/config.py",
            "def payment_api_key():",
            r'''def payment_timeout_seconds():
    """Timeout for payment provider calls, in seconds (default 10)."""
    return float(os.environ.get("PAYMENT_TIMEOUT", "10"))


def payment_api_key():''',
        ),
        (
            "tests/test_config_timeout.py",
            None,
            r'''from shop import config


def test_payment_timeout_default(monkeypatch):
    monkeypatch.delenv("PAYMENT_TIMEOUT", raising=False)
    assert config.payment_timeout_seconds() == 10.0


def test_payment_timeout_from_environment(monkeypatch):
    monkeypatch.setenv("PAYMENT_TIMEOUT", "3")
    assert config.payment_timeout_seconds() == 3.0
''',
        ),
    ],
    "pr-15": [
        (
            "shop/api.py",
            "def refund(conn, current_user, order_id):",
            r'''def list_orders(conn, current_user):
    """The current user's own orders, oldest first."""
    return orders.order_history(conn, current_user["id"])


def refund(conn, current_user, order_id):''',
        ),
        (
            "tests/test_api_orders.py",
            None,
            r'''from shop import api, inventory, orders, users


def test_list_orders_only_returns_own_orders(conn):
    a = users.create_user(conn, "a@example.com")
    b = users.create_user(conn, "b@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    orders.create_order(conn, a, pid, 1)
    orders.create_order(conn, b, pid, 1)
    mine = api.list_orders(conn, {"id": a})
    assert len(mine) == 1
    assert mine[0]["user_id"] == a
''',
        ),
    ],
    "pr-18": [
        (
            "shop/orders.py",
            "def order_summaries(conn, user_id):",
            r'''def total_spent(conn, user_id):
    """Total cents spent by a user on orders that were not refunded."""
    row = conn.execute(
        "SELECT COALESCE(SUM(total_cents), 0) FROM orders"
        " WHERE user_id = ? AND refunded = 0",
        (user_id,),
    ).fetchone()
    return row[0]


def order_summaries(conn, user_id):''',
        ),
        (
            "tests/test_total_spent.py",
            None,
            r'''from shop import inventory, orders, users


def test_total_spent_ignores_refunded_orders(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    orders.create_order(conn, uid, pid, 2)
    refunded = orders.create_order(conn, uid, pid, 1)
    orders.refund_order(conn, refunded, uid)
    assert orders.total_spent(conn, uid) == 1600


def test_total_spent_is_zero_without_orders(conn):
    assert orders.total_spent(conn, 1) == 0
''',
        ),
    ],
}
