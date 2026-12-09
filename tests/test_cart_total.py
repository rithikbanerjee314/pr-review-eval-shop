from shop import cart


def test_cart_total():
    c = cart.new_cart("a@example.com")
    cart.add_item(c, 1, 2)
    cart.add_item(c, 2, 1)
    assert cart.cart_total(c, {1: 500, 2: 250}) == 1250


def test_empty_cart_total_is_zero():
    assert cart.cart_total(cart.new_cart("a@example.com"), {}) == 0
