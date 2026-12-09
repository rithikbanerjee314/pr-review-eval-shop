from datetime import datetime, timedelta, timezone

import pytest

from shop import inventory, orders, users

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def make_order(conn, quantity=1, placed=NOW):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    oid = orders.create_order(conn, uid, pid, quantity, now=placed)
    return uid, pid, oid


def test_create_order_updates_stock_and_total(conn):
    uid, pid, oid = make_order(conn, quantity=3)
    assert inventory.get_product(conn, pid)["stock"] == 7
    assert orders.get_order(conn, oid, uid)["total_cents"] == 2400


def test_get_order_is_scoped_to_user(conn):
    uid, _, oid = make_order(conn)
    assert orders.get_order(conn, oid, uid + 1) is None


def test_order_history_and_summaries(conn):
    uid, _, _ = make_order(conn)
    assert len(orders.order_history(conn, uid)) == 1
    assert orders.order_summaries(conn, uid)[0]["name"] == "Mug"


def test_refund_within_window(conn):
    uid, pid, oid = make_order(conn, quantity=2)
    assert orders.refund_order(conn, oid, uid, now=NOW + timedelta(days=10)) == 1600
    assert inventory.get_product(conn, pid)["stock"] == 10


def test_refund_after_window(conn):
    uid, _, oid = make_order(conn)
    with pytest.raises(ValueError):
        orders.refund_order(conn, oid, uid, now=NOW + timedelta(days=45))


def test_refund_only_once(conn):
    uid, _, oid = make_order(conn)
    orders.refund_order(conn, oid, uid, now=NOW + timedelta(days=1))
    with pytest.raises(ValueError):
        orders.refund_order(conn, oid, uid, now=NOW + timedelta(days=2))
