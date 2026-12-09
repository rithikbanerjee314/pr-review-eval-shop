from shop import users


def test_label_for_user_without_address(conn):
    uid = users.create_user(conn, "a@example.com")
    label = users.shipping_label(conn, uid)
    assert "no address on file" in label.lower()
