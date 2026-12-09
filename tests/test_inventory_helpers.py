from shop import inventory


def test_to_dicts_converts_rows(conn):
    inventory.add_product(conn, "Mug", 800, stock=3)
    rows = conn.execute("SELECT * FROM products").fetchall()
    assert inventory._to_dicts(rows) == [
        {"id": 1, "name": "Mug", "price_cents": 800, "stock": 3}
    ]


def test_to_dicts_empty():
    assert inventory._to_dicts([]) == []
