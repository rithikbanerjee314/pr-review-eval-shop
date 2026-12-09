from shop import users


def test_label_normalizes_case_and_whitespace(conn):
    uid = users.create_user(conn, "A@Example.com", address="  1 main st  ")
    assert users.shipping_label(conn, uid) == "a@example.com\n1 Main St"


def test_display_name():
    assert users.display_name("jane.doe@example.com") == "Jane Doe"
