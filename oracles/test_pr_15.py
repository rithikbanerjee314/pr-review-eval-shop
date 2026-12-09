import pytest

from shop import api, inventory, orders, users


def test_user_cannot_view_someone_elses_order(conn):
    owner = users.create_user(conn, "a@example.com")
    other = users.create_user(conn, "b@example.com")
    pid = inventory.add_product(conn, "Mug", 800, stock=5)
    oid = orders.create_order(conn, owner, pid, 1)
    with pytest.raises(api.NotFound):
        api.view_order(conn, {"id": other}, oid)
    assert api.view_order(conn, {"id": owner}, oid)["id"] == oid
