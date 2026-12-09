from shop import cart


def test_add_coupon_uppercases():
    c = cart.new_cart("a@example.com")
    cart.add_coupon(c, "welcome10")
    assert c["coupons"] == ["WELCOME10"]
