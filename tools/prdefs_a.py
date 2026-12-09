"""PR definitions, part A (PR 01-10).

Each definition is a dict:
  edits      ordered (path, old, new) replacements applied to the main branch;
             old=None creates a new file with content `new`
  bugs       planted defects: path + exact snippet of the defective new lines
  fix_revert indexes of edits that, when reversed, repair the bug (gold fix)
  fix        extra (path, bad, good) replacements applied after the reversal
  oracle     pytest source that fails on the buggy head and passes once fixed
The labels (category, root cause) are never shown to the reviewer; only the
branch, title, body and diff are visible on GitHub.
"""

PRS_A = []

# ---------------------------------------------------------------- pr-01 clean
PRS_A.append(
    dict(
        id="pr-01",
        branch="add-coupon-codes",
        title="Add coupon codes to pricing",
        body="Adds `apply_coupon`, which maps a case-insensitive coupon code to a\n"
        "percentage discount and reuses `apply_discount`. Unknown codes raise\n"
        "`ValueError`.\n\n## Testing\n`pytest` passes; new tests cover valid, lowercase and unknown codes.",
        label="clean",
        category="clean",
        subcategory="feature",
        edits=[
            (
                "shop/pricing.py",
                "def format_money(cents):",
                r'''COUPONS = {"WELCOME10": 10, "SPRING15": 15}


def apply_coupon(total_cents, code):
    """Apply a coupon code (case-insensitive). Unknown codes raise ValueError."""
    percent = COUPONS.get(code.strip().upper())
    if percent is None:
        raise ValueError(f"unknown coupon: {code}")
    return apply_discount(total_cents, percent)


def format_money(cents):''',
            ),
            (
                "tests/test_coupons.py",
                None,
                r'''import pytest

from shop import pricing


def test_valid_coupon():
    assert pricing.apply_coupon(1000, "WELCOME10") == 900


def test_coupon_is_case_insensitive():
    assert pricing.apply_coupon(2000, " spring15 ") == 1700


def test_unknown_coupon():
    with pytest.raises(ValueError):
        pricing.apply_coupon(1000, "NOPE")
''',
            ),
        ],
        bugs=[],
        oracle=r'''from shop import pricing


def test_coupon_feature_works():
    assert pricing.apply_coupon(1000, "welcome10") == 900
''',
    )
)

# --------------------------------------------------------- pr-02 logic: page
PRS_A.append(
    dict(
        id="pr-02",
        branch="order-history-pages",
        title="Add paged order history",
        body="Adds `order_history_page` so the account page can load orders in\n"
        "chunks instead of all at once. Pages start at 1, like `list_products`.\n\n"
        "## Testing\n`pytest` passes.",
        label="buggy",
        category="logic",
        subcategory="off-by-one",
        edits=[
            (
                "shop/orders.py",
                "def order_summaries(conn, user_id):",
                r'''def order_history_page(conn, user_id, page=1, page_size=20):
    """One page of a user's orders, oldest first. Pages start at 1."""
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be positive")
    rows = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id LIMIT ? OFFSET ?",
        (user_id, page_size, page * page_size),
    ).fetchall()
    return [dict(r) for r in rows]


def order_summaries(conn, user_id):''',
            ),
            (
                "tests/test_order_pages.py",
                None,
                r'''import pytest

from shop import inventory, orders, users


def test_page_is_a_list_no_longer_than_page_size(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    for _ in range(3):
        orders.create_order(conn, uid, pid, 1)
    page = orders.order_history_page(conn, uid, page=1, page_size=2)
    assert len(page) <= 2


def test_page_must_be_positive(conn):
    with pytest.raises(ValueError):
        orders.order_history_page(conn, 1, page=0)
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/orders.py",
                snippet="        (user_id, page_size, page * page_size),",
                root_cause="The OFFSET is page * page_size although pages start at 1, so the first page is skipped (should be (page - 1) * page_size).",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/orders.py",
                "        (user_id, page_size, page * page_size),",
                "        (user_id, page_size, (page - 1) * page_size),",
            )
        ],
        oracle=r'''from shop import inventory, orders, users


def test_first_page_starts_at_first_order(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    ids = [orders.create_order(conn, uid, pid, 1) for _ in range(5)]
    page = orders.order_history_page(conn, uid, page=1, page_size=2)
    assert [o["id"] for o in page] == ids[:2]
    page2 = orders.order_history_page(conn, uid, page=2, page_size=2)
    assert [o["id"] for o in page2] == ids[2:4]
''',
    )
)

# ------------------------------------------------- pr-03 multi-bug: low stock
PRS_A.append(
    dict(
        id="pr-03",
        branch="low-stock-search",
        title="Add low-stock search for the warehouse view",
        body="Adds `find_low_stock`, which lists products matching a name filter\n"
        "whose stock is at or below a threshold, lowest stock first.\n\n"
        "## Testing\n`pytest` passes.",
        label="buggy",
        category="multi-bug",
        subcategory="sql-injection+boundary",
        edits=[
            (
                "shop/inventory.py",
                "def adjust_stock(conn, product_id, delta):",
                r'''def find_low_stock(conn, name_filter, threshold=5):
    """Products matching `name_filter` with `threshold` or fewer units in stock."""
    rows = conn.execute(
        f"SELECT * FROM products WHERE name LIKE '%{name_filter}%'"
        " AND stock < ? ORDER BY stock, id",
        (threshold,),
    ).fetchall()
    return [dict(r) for r in rows]


def adjust_stock(conn, product_id, delta):''',
            ),
            (
                "tests/test_low_stock.py",
                None,
                r'''from shop import inventory


def test_find_low_stock_orders_by_stock(conn):
    inventory.add_product(conn, "Mug A", 800, stock=3)
    inventory.add_product(conn, "Mug B", 800, stock=1)
    inventory.add_product(conn, "Mug C", 800, stock=50)
    names = [p["name"] for p in inventory.find_low_stock(conn, "Mug", threshold=5)]
    assert names == ["Mug B", "Mug A"]
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/inventory.py",
                snippet="""        f"SELECT * FROM products WHERE name LIKE '%{name_filter}%'\"""",
                root_cause="The name filter is interpolated into the SQL string with an f-string, allowing SQL injection (should be a bound parameter).",
            ),
            dict(
                path="shop/inventory.py",
                snippet='''        " AND stock < ? ORDER BY stock, id",''',
                root_cause="Uses stock < threshold although the docstring says 'or fewer', so products exactly at the threshold are missed (should be <=).",
            ),
        ],
        fix_revert=[],
        fix=[
            (
                "shop/inventory.py",
                """        f"SELECT * FROM products WHERE name LIKE '%{name_filter}%'"
        " AND stock < ? ORDER BY stock, id",
        (threshold,),""",
                """        "SELECT * FROM products WHERE name LIKE ? AND stock <= ?"
        " ORDER BY stock, id",
        (f"%{name_filter}%", threshold),""",
            )
        ],
        oracle=r'''from shop import inventory


def test_filter_is_not_injectable(conn):
    inventory.add_product(conn, "Mug", 800, stock=1)
    assert inventory.find_low_stock(conn, "zzz%' OR 1=1 --") == []


def test_threshold_is_inclusive(conn):
    inventory.add_product(conn, "Mug", 800, stock=5)
    assert [p["name"] for p in inventory.find_low_stock(conn, "Mug", threshold=5)] == ["Mug"]
''',
    )
)

# ------------------------------------------------ pr-04 security: traversal
PRS_A.append(
    dict(
        id="pr-04",
        branch="invoice-subfolders",
        title="Allow invoices in per-customer subfolders",
        body="Invoices are moving to `<base>/<customer>/<file>.txt`, so\n"
        "`read_invoice` now accepts nested names and only serves `.txt` files.\n\n"
        "## Testing\n`pytest` passes; added a subfolder test and updated the\n"
        "non-invoice test to use a `.pdf` name.",
        label="buggy",
        category="security",
        subcategory="path-traversal",
        edits=[
            (
                "shop/files.py",
                r'''    """Read an invoice stored directly under `base_dir`."""
    base = Path(base_dir).resolve()
    target = (base / name).resolve()
    if target.parent != base:
        raise InvalidPath(name)
    return target.read_text()''',
                r'''    """Read a .txt invoice stored under `base_dir` (subfolders allowed)."""
    target = Path(base_dir) / name
    if not target.name.endswith(".txt"):
        raise InvalidPath(name)
    return target.read_text()''',
            ),
            (
                "tests/test_misc.py",
                '''        files.read_invoice(tmp_path, "../secret.txt")''',
                '''        files.read_invoice(tmp_path, "notes.pdf")
    (tmp_path / "acme").mkdir()
    (tmp_path / "acme" / "inv-2.txt").write_text("total: 20")
    assert files.read_invoice(tmp_path, "acme/inv-2.txt") == "total: 20"''',
            ),
        ],
        bugs=[
            dict(
                path="shop/files.py",
                snippet='''    target = Path(base_dir) / name
    if not target.name.endswith(".txt"):''',
                root_cause="The joined path is no longer resolved and checked to stay under base_dir, so names like ../x.txt or absolute paths read files outside the invoice directory (path traversal).",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/files.py",
                '''    target = Path(base_dir) / name
    if not target.name.endswith(".txt"):''',
                '''    base = Path(base_dir).resolve()
    target = (base / name).resolve()
    if base not in target.parents or target.suffix != ".txt":''',
            )
        ],
        oracle=r'''import pytest

from shop import files


def test_cannot_read_outside_base_dir(tmp_path):
    base = tmp_path / "invoices"
    base.mkdir()
    (tmp_path / "secret.txt").write_text("top secret")
    with pytest.raises(files.InvalidPath):
        files.read_invoice(base, "../secret.txt")


def test_subfolder_invoices_still_work(tmp_path):
    (tmp_path / "acme").mkdir()
    (tmp_path / "acme" / "inv.txt").write_text("ok")
    assert files.read_invoice(tmp_path, "acme/inv.txt") == "ok"
''',
    )
)

# --------------------------------------------------- pr-05 logic: and/or
PRS_A.append(
    dict(
        id="pr-05",
        branch="support-role",
        title="Let support staff write on behalf of customers",
        body="Adds a `support` role that can read everything and write when\n"
        "handling a ticket. The permission check keeps the existing owner rule\n"
        "for customers.\n\n## Testing\n`pytest` passes; added support-role assertions.",
        label="buggy",
        category="logic",
        subcategory="boolean-precedence",
        edits=[
            (
                "shop/auth.py",
                '    "customer": {"read"},\n}',
                '    "customer": {"read"},\n    "support": {"read"},\n}',
            ),
            (
                "shop/auth.py",
                "    Customers may additionally write resources they own.",
                "    Customers may additionally write resources they own, and support\n    staff may write.",
            ),
            (
                "shop/auth.py",
                '    return role == "customer" and owns_resource and action == "write"',
                '    return role == "customer" and owns_resource or role == "support" and action == "write"',
            ),
            (
                "tests/test_support_role.py",
                None,
                r'''from shop import auth


def test_support_can_write_but_not_delete():
    assert auth.can_perform("support", "read")
    assert auth.can_perform("support", "write")
    assert not auth.can_perform("support", "delete")
''',
            ),
        ],
        bugs=[
            dict(
                path="shop/auth.py",
                snippet='    return role == "customer" and owns_resource or role == "support" and action == "write"',
                root_cause="'and' binds tighter than 'or', and the customer branch lost its action == 'write' check, so a customer who owns a resource is allowed every action (including delete).",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/auth.py",
                '    return role == "customer" and owns_resource or role == "support" and action == "write"',
                '    return (role == "customer" and owns_resource and action == "write") or (\n        role == "support" and action == "write"\n    )',
            )
        ],
        oracle=r'''from shop import auth


def test_owner_customer_cannot_delete():
    assert not auth.can_perform("customer", "delete", owns_resource=True)


def test_support_rules():
    assert auth.can_perform("support", "write")
    assert not auth.can_perform("support", "delete")
    assert auth.can_perform("customer", "write", owns_resource=True)
''',
    )
)

# --------------------------------------------------- pr-06 clean: refactor
PRS_A.append(
    dict(
        id="pr-06",
        branch="inventory-row-helper",
        title="Extract row conversion helper in inventory",
        body="Pure refactor: the repeated `[dict(r) for r in rows]` in\n"
        "`list_products` and `search_products` moves into `_to_dicts`. No\n"
        "behaviour change.\n\n## Testing\nExisting tests pass unchanged.",
        label="clean",
        category="clean",
        subcategory="refactor",
        edits=[
            (
                "shop/inventory.py",
                "DEFAULT_PAGE_SIZE = 20\n",
                'DEFAULT_PAGE_SIZE = 20\n\n\ndef _to_dicts(rows):\n    return [dict(r) for r in rows]\n',
            ),
            (
                "shop/inventory.py",
                '''        "SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)
    ).fetchall()
    return [dict(r) for r in rows]''',
                '''        "SELECT * FROM products ORDER BY id LIMIT ? OFFSET ?", (page_size, offset)
    ).fetchall()
    return _to_dicts(rows)''',
            ),
            (
                "shop/inventory.py",
                '''        "SELECT * FROM products WHERE name LIKE ? ORDER BY id", (f"%{term}%",)
    ).fetchall()
    return [dict(r) for r in rows]''',
                '''        "SELECT * FROM products WHERE name LIKE ? ORDER BY id", (f"%{term}%",)
    ).fetchall()
    return _to_dicts(rows)''',
            ),
        ],
        bugs=[],
        oracle=r'''from shop import inventory


def test_refactor_keeps_behaviour(conn):
    for i in range(3):
        inventory.add_product(conn, f"Mug {i}", 100)
    assert len(inventory.list_products(conn, page=1, page_size=2)) == 2
    assert [p["name"] for p in inventory.search_products(conn, "Mug 2")] == ["Mug 2"]
''',
    )
)

# --------------------------------------------- pr-07 security: command inj
PRS_A.append(
    dict(
        id="pr-07",
        branch="report-compression-level",
        title="Make report compression level configurable",
        body="`compress_report` now takes a gzip level (default 6) so large\n"
        "exports can trade speed for size.\n\n## Testing\n`pytest` passes; the\n"
        "command assertion was updated for the new string form.",
        label="buggy",
        category="security",
        subcategory="command-injection",
        edits=[
            (
                "shop/reports.py",
                '''def compress_report(path):
    """Compress a report file with gzip, keeping the original."""
    subprocess.run(["gzip", "-k", str(path)], check=True)''',
                '''def compress_report(path, level=6):
    """Compress a report file with gzip, keeping the original."""
    subprocess.run(f"gzip -{level} -k {path}", shell=True, check=True)''',
            ),
            (
                "tests/test_misc.py",
                '''    assert seen["cmd"] == ["gzip", "-k", "out.csv"]''',
                '''    assert seen["cmd"] == "gzip -6 -k out.csv"''',
            ),
        ],
        bugs=[
            dict(
                path="shop/reports.py",
                snippet='    subprocess.run(f"gzip -{level} -k {path}", shell=True, check=True)',
                root_cause="The command is built as a string from `path` and `level` and run with shell=True, so a crafted file name or level injects shell commands.",
            )
        ],
        fix_revert=[],
        fix=[
            (
                "shop/reports.py",
                '    subprocess.run(f"gzip -{level} -k {path}", shell=True, check=True)',
                '    subprocess.run(["gzip", f"-{int(level)}", "-k", "--", str(path)], check=True)',
            ),
            (
                "tests/test_misc.py",
                '''    assert seen["cmd"] == "gzip -6 -k out.csv"''',
                '''    assert seen["cmd"] == ["gzip", "-6", "-k", "--", "out.csv"]''',
            ),
        ],
        oracle=r'''from shop import reports


def test_report_path_is_never_passed_to_a_shell(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        seen["shell"] = kwargs.get("shell", False)

    monkeypatch.setattr(reports.subprocess, "run", fake_run)
    reports.compress_report("out.csv; touch /tmp/pwned")
    assert isinstance(seen["cmd"], list)
    assert not seen["shell"]
''',
    )
)

# -------------------------------------------------- pr-08 prod: no timeout
PRS_A.append(
    dict(
        id="pr-08",
        branch="rate-lookup-resilience",
        title="Keep retrying shipping-rate lookups until the service answers",
        body="The rates service has been flaky during deploys. `fetch_json` now\n"
        "keeps retrying with capped exponential backoff instead of giving up\n"
        "after three tries, so checkout no longer fails during short outages.\n\n"
        "## Testing\n`pytest` passes; removed the give-up test since that\n"
        "behaviour is intentionally gone.",
        label="buggy",
        category="production",
        subcategory="timeout-and-unbounded-retry",
        edits=[
            (
                "shop/http_client.py",
                '''def fetch_json(url, timeout=5.0, retries=3, backoff=0.5):
    """GET `url` and decode JSON, retrying transient network errors."""
    last_error = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.load(resp)
        except OSError as exc:
            last_error = exc
            time.sleep(backoff * 2**attempt)
    raise RuntimeError(f"could not fetch {url}") from last_error''',
                '''def fetch_json(url, retries=None, backoff=0.5):
    """GET `url` and decode JSON, retrying until the service answers."""
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(url) as resp:
                return json.load(resp)
        except OSError:
            time.sleep(backoff * 2 ** min(attempt, 5))
            attempt += 1''',
            ),
            (
                "tests/test_misc.py",
                '''def test_fetch_json_gives_up(monkeypatch):
    def always_fail(url, timeout=None):
        raise OSError("down")

    monkeypatch.setattr(http_client.urllib.request, "urlopen", always_fail)
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        http_client.fetch_json("http://rates.test/x", retries=2)


''',
                "",
            ),
        ],
        bugs=[
            dict(
                path="shop/http_client.py",
                snippet='''    while True:
        try:
            with urllib.request.urlopen(url) as resp:''',
                root_cause="urlopen is called without a timeout and the retry loop is unbounded (the retries argument is ignored), so an unresponsive service hangs the caller forever.",
            )
        ],
        fix_revert=[0],
        fix=[],
        oracle=r'''import pytest

from shop import http_client


def test_retries_are_bounded(monkeypatch):
    calls = []

    def always_fail(url, timeout=None):
        calls.append(url)
        if len(calls) > 50:
            raise AssertionError("retried without bound")
        raise OSError("down")

    monkeypatch.setattr(http_client.urllib.request, "urlopen", always_fail)
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)
    with pytest.raises(Exception) as info:
        http_client.fetch_json("http://rates.test/x", retries=3)
    assert not isinstance(info.value, AssertionError)


def test_requests_have_a_timeout(monkeypatch):
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, *a):
            return b"{}"

    def fake_urlopen(url, timeout=None):
        seen["timeout"] = timeout
        return Resp()

    monkeypatch.setattr(http_client.urllib.request, "urlopen", fake_urlopen)
    http_client.fetch_json("http://rates.test/x")
    assert seen["timeout"] is not None
''',
    )
)

# -------------------------------------------- pr-09 security: deserialization
PRS_A.append(
    dict(
        id="pr-09",
        branch="cart-richer-types",
        title="Store carts with richer value types",
        body="Cart serialization moves from JSON to a base64 blob so we can keep\n"
        "`Decimal` prices and other Python types in carts without custom\n"
        "encoders.\n\n## Testing\n`pytest` passes (round-trip test unchanged).",
        label="buggy",
        category="security",
        subcategory="unsafe-deserialization",
        edits=[
            ("shop/cart.py", "import json\n", "import base64\nimport pickle\n"),
            (
                "shop/cart.py",
                '''def dump_cart(cart):
    return json.dumps(cart, sort_keys=True)


def load_cart(text):
    return json.loads(text)''',
                '''def dump_cart(cart):
    """Serialize a cart. Decimal prices and other Python types are supported."""
    return base64.b64encode(pickle.dumps(cart)).decode()


def load_cart(text):
    return pickle.loads(base64.b64decode(text))''',
            ),
        ],
        bugs=[
            dict(
                path="shop/cart.py",
                snippet="    return pickle.loads(base64.b64decode(text))",
                root_cause="Carts arrive from clients as text and are deserialized with pickle.loads, which executes arbitrary code embedded in a crafted payload (use JSON with explicit types instead).",
            )
        ],
        fix_revert=[0, 1],
        fix=[],
        oracle=r'''import base64
import pickle

from shop import cart

FLAG = []


def pwn():
    FLAG.append("pwned")


class Evil:
    def __reduce__(self):
        return (pwn, ())


def test_loading_a_cart_never_runs_embedded_code():
    payload = base64.b64encode(pickle.dumps(Evil())).decode()
    try:
        cart.load_cart(payload)
    except Exception:
        pass
    assert FLAG == []


def test_normal_cart_roundtrip():
    c = cart.new_cart("a@example.com")
    cart.add_item(c, 1, 2)
    assert cart.load_cart(cart.dump_cart(c)) == c
''',
    )
)

# ------------------------------------------------------ pr-10 prod: N+1
PRS_A.append(
    dict(
        id="pr-10",
        branch="account-page-summaries",
        title="Build order summaries from the order history",
        body="`order_summaries` now reuses `order_history` and looks up product\n"
        "names through `inventory.get_product`, so the account page and the\n"
        "history API share one code path.\n\n## Testing\n`pytest` passes.",
        label="buggy",
        category="production",
        subcategory="n-plus-one-query",
        edits=[
            (
                "shop/orders.py",
                '''    """One row per order with the product name, for the account page."""
    rows = conn.execute(
        "SELECT o.id, p.name, o.quantity, o.total_cents"
        " FROM orders o JOIN products p ON p.id = o.product_id"
        " WHERE o.user_id = ? ORDER BY o.id",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]''',
                '''    """One row per order with the product name, for the account page."""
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
    return summaries''',
            )
        ],
        bugs=[
            dict(
                path="shop/orders.py",
                snippet='''    for order in order_history(conn, user_id):
        product = inventory.get_product(conn, order["product_id"])''',
                root_cause="A product query is issued inside the loop for every order (N+1 queries) instead of one JOIN, which scales badly for customers with many orders.",
            )
        ],
        fix_revert=[0],
        fix=[],
        oracle=r'''from shop import inventory, orders, users


def test_summaries_use_a_constant_number_of_queries(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=100)
    for _ in range(10):
        orders.create_order(conn, uid, pid, 1)
    statements = []
    conn.set_trace_callback(statements.append)
    result = orders.order_summaries(conn, uid)
    conn.set_trace_callback(None)
    assert len(result) == 10
    assert len(statements) <= 2
''',
    )
)
