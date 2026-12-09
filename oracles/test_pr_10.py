from shop import inventory, orders, users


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
