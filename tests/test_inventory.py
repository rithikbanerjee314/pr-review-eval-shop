import pytest

from shop import inventory


def test_add_and_get_product(conn):
    pid = inventory.add_product(conn, "Mug", 800, stock=3)
    assert inventory.get_product(conn, pid)["name"] == "Mug"
    assert inventory.get_product(conn, 999) is None


def test_list_products_pages(conn):
    for i in range(5):
        inventory.add_product(conn, f"item{i}", 100)
    first, total = inventory.list_products(conn, page=1, page_size=2)
    second, _ = inventory.list_products(conn, page=2, page_size=2)
    assert total == 5
    assert [p["name"] for p in first] == ["item0", "item1"]
    assert [p["name"] for p in second] == ["item2", "item3"]


def test_list_products_rejects_bad_page(conn):
    with pytest.raises(ValueError):
        inventory.list_products(conn, page=0)


def test_search_products(conn):
    inventory.add_product(conn, "Red Mug", 800)
    inventory.add_product(conn, "Blue Plate", 1200)
    assert [p["name"] for p in inventory.search_products(conn, "Mug")] == ["Red Mug"]


def test_adjust_stock(conn):
    pid = inventory.add_product(conn, "Mug", 800, stock=2)
    inventory.adjust_stock(conn, pid, -2)
    assert inventory.get_product(conn, pid)["stock"] == 0
    with pytest.raises(ValueError):
        inventory.adjust_stock(conn, pid, -1)
    with pytest.raises(KeyError):
        inventory.adjust_stock(conn, 999, 1)
