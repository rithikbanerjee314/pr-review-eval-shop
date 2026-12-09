from shop import pricing


def test_coupon_feature_works():
    assert pricing.apply_coupon(1000, "welcome10") == 900
