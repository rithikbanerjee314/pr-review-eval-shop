from shop import inventory


def test_find_low_stock_orders_by_stock(conn):
    inventory.add_product(conn, "Mug A", 800, stock=3)
    inventory.add_product(conn, "Mug B", 800, stock=1)
    inventory.add_product(conn, "Mug C", 800, stock=50)
    names = [p["name"] for p in inventory.find_low_stock(conn, "Mug", threshold=5)]
    assert names == ["Mug B", "Mug A"]
