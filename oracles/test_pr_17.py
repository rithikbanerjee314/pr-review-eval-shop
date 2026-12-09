from shop import cart


def test_carts_do_not_share_coupon_lists():
    a = cart.new_cart("a@example.com")
    b = cart.new_cart("b@example.com")
    cart.add_coupon(a, "welcome10")
    assert b["coupons"] == []
