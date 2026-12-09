from shop import inventory, orders, users


def test_total_spent_ignores_refunded_orders(conn):
    uid = users.create_user(conn, "a@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    orders.create_order(conn, uid, pid, 2)
    refunded = orders.create_order(conn, uid, pid, 1)
    orders.refund_order(conn, refunded, uid)
    assert orders.total_spent(conn, uid) == 1600


def test_total_spent_is_zero_without_orders(conn):
    assert orders.total_spent(conn, 1) == 0
