import pytest

from shop import inventory


def test_search_term_is_not_injectable(conn):
    inventory.add_product(conn, "Mug", 800)
    assert inventory.search_products(conn, "zzz%' OR 1=1 --") == []


def test_sort_must_be_a_known_column(conn):
    inventory.add_product(conn, "Mug", 800)
    with pytest.raises(Exception):
        inventory.search_products(conn, "Mug", sort="id; DROP TABLE products")
