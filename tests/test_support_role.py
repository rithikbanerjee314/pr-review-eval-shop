from shop import auth


def test_support_can_write_but_not_delete():
    assert auth.can_perform("support", "read")
    assert auth.can_perform("support", "write")
    assert not auth.can_perform("support", "delete")
