from shop import api, inventory, orders, users


def test_list_orders_only_returns_own_orders(conn):
    a = users.create_user(conn, "a@example.com")
    b = users.create_user(conn, "b@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=10)
    orders.create_order(conn, a, pid, 1)
    orders.create_order(conn, b, pid, 1)
    mine = api.list_orders(conn, {"id": a})
    assert len(mine) == 1
    assert mine[0]["user_id"] == a
