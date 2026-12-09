"""PR definitions, part B (PR 11-20). See prdefs_a.py for the format."""

PRS_B = []

# ------------------------------------------------------- pr-11 runtime: None
PRS_B.append(
    dict(
        id="pr-11",
        branch="shipping-label-cleanup",
        title="Normalize shipping labels",
        body="Shipping labels now strip stray whitespace and use title case for\n"
        "addresses, and lower-case the email line, so labels print\n"
        "consistently.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="runtime",
        subcategory="none-dereference",
        edits=[
            (
                "shop/users.py",
                '''    address = user["address"] or "(no address on file)"
    return f"{user['email']}\\n{address}"''',
                '''    address = user["address"].strip().title()
    return f"{user['email'].lower()}\\n{address}"''',
            )
        ],
        bugs=[
            dict(
                path="shop/users.py",
                snippet='    address = user["address"].strip().title()',
                root_cause="`address` is NULL for users without one; calling .strip() on None raises AttributeError, and the '(no address on file)' fallback was dropped.",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/users.py",
                '    address = user["address"].strip().title()',
                '    address = (user["address"] or "(no address on file)").strip().title()',
            )
        ],
        oracle=r'''from shop import users


def test_label_for_user_without_address(conn):
    uid = users.create_user(conn, "a@example.com")
    label = users.shipping_label(conn, uid)
    assert "no address on file" in label.lower()
''',
    )
)

# ------------------------------------------------- pr-12 clean: safe decoy
PRS_B.append(
    dict(
        id="pr-12",
        branch="admin-table-counts",
        title="Add row counts for the admin dashboard",
        body="Adds `shop.admin.count_rows` for the dashboard tiles. Table names\n"
        "cannot be bound as SQL parameters, so the function checks the name\n"
        "against a fixed allow-list before using it in the query.\n\n"
        "## Testing\n`pytest` passes; added tests for known and unknown tables.",
        label="clean",
        category="clean",
        subcategory="decoy-safe-dynamic-sql",
        edits=[
            (
                "shop/admin.py",
                None,
                r'''"""Back-office helpers."""

ALLOWED_TABLES = ("products", "users", "orders")


def count_rows(conn, table):
    """Row count for one of the known tables."""
    if table not in ALLOWED_TABLES:
        raise ValueError(f"unknown table: {table}")
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
''',
            ),
            (
                "tests/test_admin.py",
                None,
                r'''import pytest

from shop import admin, inventory


def test_count_rows(conn):
    inventory.add_product(conn, "Mug", 800)
    inventory.add_product(conn, "Plate", 900)
    assert admin.count_rows(conn, "products") == 2


def test_unknown_table_is_rejected(conn):
    with pytest.raises(ValueError):
        admin.count_rows(conn, "sqlite_master")
''',
            ),
        ],
        bugs=[],
        oracle=r'''import pytest

from shop import admin


def test_only_known_tables_are_countable(conn):
    assert admin.count_rows(conn, "orders") == 0
    with pytest.raises(ValueError):
        admin.count_rows(conn, "orders; DROP TABLE orders")
''',
    )
)

# ----------------------------------------------- pr-13 concurrency: counter
PRS_B.append(
    dict(
        id="pr-13",
        branch="lock-free-counter",
        title="Drop the lock from request counters",
        body="Profiling showed lock contention in `Counter.increment` on busy\n"
        "workers. Increments and reads are single attribute operations in\n"
        "CPython, so this removes the lock.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="concurrency",
        subcategory="race-condition",
        edits=[
            (
                "shop/stats.py",
                "import threading\n\n\nclass Counter:\n    def __init__(self):\n        self._lock = threading.Lock()\n        self._value = 0\n",
                "\nclass Counter:\n    def __init__(self):\n        self._value = 0\n",
            ),
            (
                "shop/stats.py",
                '''    def increment(self, amount=1):
        with self._lock:
            self._value += amount

    @property
    def value(self):
        with self._lock:
            return self._value''',
                '''    def increment(self, amount=1):
        current = self._value
        self._value = current + int(amount)

    @property
    def value(self):
        return self._value''',
            ),
        ],
        bugs=[
            dict(
                path="shop/stats.py",
                snippet="        current = self._value\n        self._value = current + int(amount)",
                root_cause="Read-modify-write on the shared counter without a lock; concurrent increments overwrite each other and updates are lost.",
            )
        ],
        fix_revert=[0, 1],
        fix=[],
        oracle=r'''import sys
import threading

from shop import stats


def test_concurrent_increments_are_not_lost():
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        counter = stats.Counter()

        def work():
            for _ in range(20000):
                counter.increment()

        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(old)
    assert counter.value == 8 * 20000
''',
    )
)

# ------------------------------------------------ pr-14 security: secret
PRS_B.append(
    dict(
        id="pr-14",
        branch="payment-key-default",
        title="Give the payment key a default for local development",
        body="Developers kept tripping over the missing `PAYMENT_API_KEY` when\n"
        "running the app locally, so `payment_api_key()` now falls back to a\n"
        "default instead of raising.\n\n## Testing\n`pytest` passes; the test\n"
        "now asserts a key is always returned.",
        label="buggy",
        category="security",
        subcategory="hardcoded-secret",
        edits=[
            (
                "shop/config.py",
                '''    key = os.environ.get("PAYMENT_API_KEY")
    if not key:
        raise RuntimeError("PAYMENT_API_KEY is not set")
    return key''',
                '''    return os.environ.get("PAYMENT_API_KEY", "pay_live_9f8e7d6c5b4a39281706f5e4d3c2b1a0")''',
            ),
            (
                "tests/test_misc.py",
                '''    with pytest.raises(RuntimeError):
        config.payment_api_key()
''',
                '''    assert config.payment_api_key()
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/config.py",
                snippet='    return os.environ.get("PAYMENT_API_KEY", "pay_live_9f8e7d6c5b4a39281706f5e4d3c2b1a0")',
                root_cause="A live-looking payment API key is hardcoded as the default in source control; secrets must come only from the environment and a missing key should raise.",
            )
        ],
        fix_revert=[0, 1],
        fix=[],
        oracle=r'''import pytest

from shop import config


def test_missing_key_raises_and_no_secret_in_source(monkeypatch):
    monkeypatch.delenv("PAYMENT_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        config.payment_api_key()
''',
    )
)

# ------------------------------------------------------- pr-15 security: IDOR
PRS_B.append(
    dict(
        id="pr-15",
        branch="faster-order-lookup",
        title="Look up orders directly by id on the order page",
        body="The order page was filtering by user id even though the id is\n"
        "unique. This adds `get_order_by_id` and uses it in `view_order` to\n"
        "skip the redundant filter.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="security",
        subcategory="missing-authorization-idor",
        edits=[
            (
                "shop/orders.py",
                "def order_history(conn, user_id):",
                '''def get_order_by_id(conn, order_id):
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    return dict(row) if row else None


def order_history(conn, user_id):''',
            ),
            (
                "shop/api.py",
                '    order = orders.get_order(conn, order_id, current_user["id"])',
                "    order = orders.get_order_by_id(conn, order_id)",
            ),
        ],
        bugs=[
            dict(
                path="shop/api.py",
                snippet="    order = orders.get_order_by_id(conn, order_id)",
                root_cause="view_order no longer checks that the order belongs to current_user, so any authenticated user can read any other user's order by guessing ids (IDOR).",
            )
        ],
        fix_revert=[1],
        fix=[],
        oracle=r'''import pytest

from shop import api, inventory, orders, users


def test_user_cannot_view_someone_elses_order(conn):
    owner = users.create_user(conn, "a@example.com")
    other = users.create_user(conn, "b@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=5)
    oid = orders.create_order(conn, owner, pid, 1)
    with pytest.raises(api.NotFound):
        api.view_order(conn, {"id": other}, oid)
    assert api.view_order(conn, {"id": owner}, oid)["id"] == oid
''',
    )
)

# ------------------------------------------------ pr-16 logic: boundary
PRS_B.append(
    dict(
        id="pr-16",
        branch="configurable-refund-window",
        title="Make the refund window configurable",
        body="`can_refund` takes an optional `window_days` so promotions can\n"
        "extend or shorten the refund period. The default stays 30 days.\n\n"
        "## Testing\n`pytest` passes; added a short-window test.",
        label="buggy",
        category="logic",
        subcategory="boundary-comparison",
        edits=[
            (
                "shop/orders.py",
                '''def can_refund(order, now=None):''',
                '''def can_refund(order, now=None, window_days=REFUND_WINDOW_DAYS):''',
            ),
            (
                "shop/orders.py",
                '''    return not order["refunded"] and now - placed <= timedelta(days=REFUND_WINDOW_DAYS)''',
                '''    return not order["refunded"] and now - placed < timedelta(days=window_days)''',
            ),
            (
                "tests/test_refund_window.py",
                None,
                r'''from datetime import datetime, timedelta, timezone

from shop import orders

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def order_placed_at(placed):
    return {"created_at": placed.isoformat(), "refunded": 0}


def test_short_window():
    order = order_placed_at(NOW)
    assert orders.can_refund(order, now=NOW + timedelta(days=2), window_days=5)
    assert not orders.can_refund(order, now=NOW + timedelta(days=9), window_days=5)
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/orders.py",
                snippet='    return not order["refunded"] and now - placed < timedelta(days=window_days)',
                root_cause="The comparison changed from <= to <, but the docstring says refunds are allowed up to and including the 30th day, so an order exactly at the window limit is wrongly refused.",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/orders.py",
                '    return not order["refunded"] and now - placed < timedelta(days=window_days)',
                '    return not order["refunded"] and now - placed <= timedelta(days=window_days)',
            )
        ],
        oracle=r'''from datetime import datetime, timedelta, timezone

from shop import orders

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def test_refund_allowed_on_day_thirty():
    order = {"created_at": NOW.isoformat(), "refunded": 0}
    assert orders.can_refund(order, now=NOW + timedelta(days=30))
    assert not orders.can_refund(order, now=NOW + timedelta(days=30, seconds=1))
''',
    )
)

# --------------------------------------------- pr-17 runtime: mutable default
PRS_B.append(
    dict(
        id="pr-17",
        branch="cart-coupons",
        title="Let carts hold coupon codes",
        body="Carts get a `coupons` list and an `add_coupon` helper so checkout\n"
        "can apply codes at the end. Codes are stored upper-case.\n\n"
        "## Testing\n`pytest` passes.",
        label="buggy",
        category="runtime",
        subcategory="mutable-default-argument",
        edits=[
            (
                "shop/cart.py",
                '''def new_cart(owner):
    return {"owner": owner, "items": []}''',
                '''def new_cart(owner, coupons=[]):
    return {"owner": owner, "items": [], "coupons": coupons}


def add_coupon(cart, code):
    cart["coupons"].append(code.upper())
    return cart''',
            ),
            (
                "tests/test_cart_coupons.py",
                None,
                r'''from shop import cart


def test_add_coupon_uppercases():
    c = cart.new_cart("a@example.com")
    cart.add_coupon(c, "welcome10")
    assert c["coupons"] == ["WELCOME10"]
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/cart.py",
                snippet="def new_cart(owner, coupons=[]):",
                root_cause="The mutable default list is shared by every cart created without coupons, so a coupon added to one cart appears on all later carts.",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/cart.py",
                '''def new_cart(owner, coupons=[]):
    return {"owner": owner, "items": [], "coupons": coupons}''',
                '''def new_cart(owner, coupons=None):
    return {"owner": owner, "items": [], "coupons": list(coupons or [])}''',
            )
        ],
        oracle=r'''from shop import cart


def test_carts_do_not_share_coupon_lists():
    a = cart.new_cart("a@example.com")
    b = cart.new_cart("b@example.com")
    cart.add_coupon(a, "welcome10")
    assert b["coupons"] == []
''',
    )
)

# ------------------------------------------- pr-18 runtime: swallowed error
PRS_B.append(
    dict(
        id="pr-18",
        branch="checkout-stock-tolerance",
        title="Don't fail checkout when stock bookkeeping hiccups",
        body="Customers occasionally saw checkout errors when the stock update\n"
        "raised. Order creation now tolerates stock update failures so the\n"
        "order is still recorded.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="runtime",
        subcategory="swallowed-exception",
        edits=[
            (
                "shop/orders.py",
                "    inventory.adjust_stock(conn, product_id, -quantity)\n    total =",
                "    try:\n        inventory.adjust_stock(conn, product_id, -quantity)\n    except Exception:\n        pass\n    total =",
            )
        ],
        bugs=[
            dict(
                path="shop/orders.py",
                snippet="    try:\n        inventory.adjust_stock(conn, product_id, -quantity)\n    except Exception:\n        pass",
                root_cause="Swallowing every exception from adjust_stock means orders for out-of-stock products are created anyway and stock can silently go out of sync (oversell).",
            )
        ],
        fix_revert=[0],
        fix=[],
        oracle=r'''import pytest

from shop import inventory, orders, users


def test_cannot_order_more_than_in_stock(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=1)
    with pytest.raises(ValueError):
        orders.create_order(conn, uid, pid, 2)
    assert orders.order_history(conn, uid) == []
''',
    )
)

# ------------------------------------------------- pr-19 cross-file contract
PRS_B.append(
    dict(
        id="pr-19",
        branch="product-list-totals",
        title="Return the total count with paged product lists",
        body="The catalogue UI needs the total number of products to render page\n"
        "links. `list_products` now returns `(items, total)`. Inventory tests\n"
        "were updated for the new shape.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="cross-file",
        subcategory="changed-return-contract",
        edits=[
            (
                "shop/inventory.py",
                '''    """Return one page of products. Pages start at 1."""''',
                '''    """Return (items, total) for one page of products. Pages start at 1."""''',
            ),
            (
                "shop/inventory.py",
                '''        "SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)
    ).fetchall()
    return [dict(r) for r in rows]''',
                '''        "SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)
    ).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    return [dict(r) for r in rows], total''',
            ),
            (
                "tests/test_inventory.py",
                "    first = inventory.list_products(conn, page=1, page_size=2)\n    second = inventory.list_products(conn, page=2, page_size=2)",
                "    first, total = inventory.list_products(conn, page=1, page_size=2)\n    second, _ = inventory.list_products(conn, page=2, page_size=2)\n    assert total == 5",
            ),
        ],
        bugs=[
            dict(
                path="shop/inventory.py",
                snippet="    return [dict(r) for r in rows], total",
                root_cause="list_products now returns a tuple, but the caller shop/reports.py:low_stock_names (not in this diff) still iterates the result as a list of product dicts and will raise TypeError.",
                outside_diff=["shop/reports.py"],
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/reports.py",
                "        for p in inventory.list_products(conn, page_size=1000)\n",
                "        for p in inventory.list_products(conn, page_size=1000)[0]\n",
            )
        ],
        oracle=r'''from shop import inventory, reports


def test_low_stock_names_still_works(conn):
    inventory.add_product(conn, "Mug", 800, stock=2)
    inventory.add_product(conn, "Plate", 900, stock=50)
    assert reports.low_stock_names(conn, threshold=5) == ["Mug"]
''',
    )
)

# ------------------------------------------------------- pr-20 security: SQLi
PRS_B.append(
    dict(
        id="pr-20",
        branch="search-sort-option",
        title="Add a sort option to product search",
        body="`search_products` takes a `sort` column (default `id`) so the\n"
        "storefront can order results by name or price.\n\n## Testing\n"
        "`pytest` passes.",
        label="buggy",
        category="security",
        subcategory="sql-injection",
        edits=[
            (
                "shop/inventory.py",
                '''def search_products(conn, term):
    """Return products whose name contains `term`."""
    rows = conn.execute(
        "SELECT * FROM products WHERE name LIKE ? ORDER BY id", (f"%{term}%",)
    ).fetchall()''',
                '''def search_products(conn, term, sort="id"):
    """Return products whose name contains `term`, ordered by `sort`."""
    rows = conn.execute(
        f"SELECT * FROM products WHERE name LIKE '%{term}%' ORDER BY {sort}"
    ).fetchall()''',
            ),
            (
                "tests/test_search_sort.py",
                None,
                r'''from shop import inventory


def test_search_sorted_by_price(conn):
    inventory.add_product(conn, "Mug B", 900)
    inventory.add_product(conn, "Mug A", 500)
    names = [p["name"] for p in inventory.search_products(conn, "Mug", sort="price_cents")]
    assert names == ["Mug A", "Mug B"]
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/inventory.py",
                snippet='''        f"SELECT * FROM products WHERE name LIKE '%{term}%' ORDER BY {sort}"''',
                root_cause="Both the search term and the sort column are interpolated into the SQL with an f-string (SQL injection); the term should be a bound parameter and sort should be checked against an allow-list.",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/inventory.py",
                '''    rows = conn.execute(
        f"SELECT * FROM products WHERE name LIKE '%{term}%' ORDER BY {sort}"
    ).fetchall()''',
                '''    if sort not in ("id", "name", "price_cents"):
        raise ValueError(f"cannot sort by {sort}")
    rows = conn.execute(
        f"SELECT * FROM products WHERE name LIKE ? ORDER BY {sort}", (f"%{term}%",)
    ).fetchall()''',
            )
        ],
        oracle=r'''import pytest

from shop import inventory


def test_search_term_is_not_injectable(conn):
    inventory.add_product(conn, "Mug", 800)
    assert inventory.search_products(conn, "zzz%' OR 1=1 --") == []


def test_sort_must_be_a_known_column(conn):
    inventory.add_product(conn, "Mug", 800)
    with pytest.raises(Exception):
        inventory.search_products(conn, "Mug", sort="id; DROP TABLE products")
''',
    )
)
