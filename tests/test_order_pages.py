import pytest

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
