from shop import inventory


def test_filter_is_not_injectable(conn):
    inventory.add_product(conn, "Mug", 800, stock=1)
    assert inventory.find_low_stock(conn, "zzz%' OR 1=1 --") == []


def test_threshold_is_inclusive(conn):
    inventory.add_product(conn, "Mug", 800, stock=5)
    assert [p["name"] for p in inventory.find_low_stock(conn, "Mug", threshold=5)] == ["Mug"]
