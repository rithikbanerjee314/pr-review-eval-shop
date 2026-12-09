from shop import inventory


def test_refactor_keeps_behaviour(conn):
    for i in range(3):
        inventory.add_product(conn, f"Mug {i}", 100)
    assert len(inventory.list_products(conn, page=1, page_size=2)) == 2
    assert [p["name"] for p in inventory.search_products(conn, "Mug 2")] == ["Mug 2"]
