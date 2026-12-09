from shop import auth


def test_owner_customer_cannot_delete():
    assert not auth.can_perform("customer", "delete", owns_resource=True)


def test_support_rules():
    assert auth.can_perform("support", "write")
    assert not auth.can_perform("support", "delete")
    assert auth.can_perform("customer", "write", owns_resource=True)
