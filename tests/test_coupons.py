import pytest

from shop import pricing


def test_valid_coupon():
    assert pricing.apply_coupon(1000, "WELCOME10") == 900


def test_coupon_is_case_insensitive():
    assert pricing.apply_coupon(2000, " spring15 ") == 1700


def test_unknown_coupon():
    with pytest.raises(ValueError):
        pricing.apply_coupon(1000, "NOPE")
