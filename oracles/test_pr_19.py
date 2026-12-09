from shop import inventory, reports


def test_low_stock_names_still_works(conn):
    inventory.add_product(conn, "Mug", 800, stock=2)
    inventory.add_product(conn, "Plate", 900, stock=50)
    assert reports.low_stock_names(conn, threshold=5) == ["Mug"]
