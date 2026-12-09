from shop import inventory, orders, users


def test_first_page_starts_at_first_order(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    ids = [orders.create_order(conn, uid, pid, 1) for _ in range(5)]
    page = orders.order_history_page(conn, uid, page=1, page_size=2)
    assert [o["id"] for o in page] == ids[:2]
    page2 = orders.order_history_page(conn, uid, page=2, page_size=2)
    assert [o["id"] for o in page2] == ids[2:4]
