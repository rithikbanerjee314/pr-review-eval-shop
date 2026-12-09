import json
import subprocess
import threading

import pytest

from shop import api, auth, cart, config, files, http_client, inventory, orders
from shop import pricing, reports, stats, users


def test_pricing():
    assert pricing.apply_discount(1000, 10) == 900
    assert pricing.apply_discount(999, 50) == 499
    with pytest.raises(ValueError):
        pricing.apply_discount(1000, 101)
    assert pricing.format_money(1234) == "$12.34"
    assert pricing.format_money(-5) == "-$0.05"


def test_password_roundtrip():
    stored = auth.hash_password("hunter2")
    assert auth.verify_password("hunter2", stored)
    assert not auth.verify_password("hunter3", stored)


def test_permissions():
    assert auth.can_perform("admin", "delete")
    assert auth.can_perform("staff", "write")
    assert not auth.can_perform("staff", "delete")
    assert auth.can_perform("customer", "read")
    assert not auth.can_perform("customer", "write")
    assert auth.can_perform("customer", "write", owns_resource=True)
    assert not auth.can_perform("nobody", "read")


def test_read_invoice(tmp_path):
    (tmp_path / "inv-1.txt").write_text("total: 10")
    assert files.read_invoice(tmp_path, "inv-1.txt") == "total: 10"
    with pytest.raises(files.InvalidPath):
        files.read_invoice(tmp_path, "notes.pdf")
    (tmp_path / "acme").mkdir()
    (tmp_path / "acme" / "inv-2.txt").write_text("total: 20")
    assert files.read_invoice(tmp_path, "acme/inv-2.txt") == "total: 20"


def test_cart_roundtrip():
    c = cart.new_cart("a@example.com")
    cart.add_item(c, 1, 2)
    cart.add_item(c, 1)
    assert c["items"] == [{"product_id": 1, "quantity": 3}]
    assert cart.load_cart(cart.dump_cart(c)) == c
    with pytest.raises(ValueError):
        cart.add_item(c, 2, 0)


def test_payment_key_comes_from_environment(monkeypatch):
    monkeypatch.delenv("PAYMENT_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        config.payment_api_key()
    monkeypatch.setenv("PAYMENT_API_KEY", "abc")
    assert config.payment_api_key() == "abc"


def test_fetch_json_retries_then_succeeds(monkeypatch):
    calls = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, *a):
            return json.dumps({"ok": True}).encode()

    def fake_urlopen(url, timeout=None):
        calls.append(url)
        if len(calls) < 2:
            raise OSError("boom")
        return Resp()

    monkeypatch.setattr(http_client.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)
    assert http_client.fetch_json("http://rates.test/x") == {"ok": True}
    assert len(calls) == 2


def test_fetch_json_gives_up(monkeypatch):
    def always_fail(url, timeout=None):
        raise OSError("down")

    monkeypatch.setattr(http_client.urllib.request, "urlopen", always_fail)
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        http_client.fetch_json("http://rates.test/x", retries=2)


def test_counter_counts_across_threads():
    counter = stats.Counter()
    threads = [
        threading.Thread(target=lambda: [counter.increment() for _ in range(500)])
        for _ in range(4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert counter.value == 2000


def test_compress_report_runs_gzip(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        reports.subprocess, "run", lambda cmd, **kw: seen.setdefault("cmd", cmd)
    )
    reports.compress_report("out.csv")
    assert seen["cmd"] == ["gzip", "-k", "out.csv"]


def test_shipping_label(conn):
    uid = users.create_user(conn, "a@example.com", address="1 Main St")
    assert users.shipping_label(conn, uid) == "a@example.com\n1 Main St"
    with pytest.raises(KeyError):
        users.shipping_label(conn, 999)


def test_view_order_returns_the_order(conn):
    owner = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=5)
    oid = orders.create_order(conn, owner, pid, 1)
    assert api.view_order(conn, {"id": owner}, oid)["id"] == oid


def test_refund_handler_requires_permission(conn):
    uid = users.create_user(conn, "a@example.com", role="nobody")
    with pytest.raises(api.Forbidden):
        api.refund(conn, {"id": uid, "role": "nobody"}, 1)
