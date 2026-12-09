import pytest

from shop import admin


def test_only_known_tables_are_countable(conn):
    assert admin.count_rows(conn, "orders") == 0
    with pytest.raises(ValueError):
        admin.count_rows(conn, "orders; DROP TABLE orders")
