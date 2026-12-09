import pytest

from shop import inventory, orders, users


def test_cannot_order_more_than_in_stock(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=1)
    with pytest.raises(ValueError):
        orders.create_order(conn, uid, pid, 2)
    assert orders.order_history(conn, uid) == []
