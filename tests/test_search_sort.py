from shop import inventory


def test_search_sorted_by_price(conn):
    inventory.add_product(conn, "Mug B", 900)
    inventory.add_product(conn, "Mug A", 500)
    names = [p["name"] for p in inventory.search_products(conn, "Mug", sort="price_cents")]
    assert names == ["Mug A", "Mug B"]
