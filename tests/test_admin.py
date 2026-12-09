import pytest

from shop import admin, inventory


def test_count_rows(conn):
    inventory.add_product(conn, "Mug", 800)
    inventory.add_product(conn, "Plate", 900)
    assert admin.count_rows(conn, "products") == 2


def test_unknown_table_is_rejected(conn):
    with pytest.raises(ValueError):
        admin.count_rows(conn, "sqlite_master")
