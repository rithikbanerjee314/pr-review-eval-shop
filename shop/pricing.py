"""Price calculations. All amounts are integer cents."""


def apply_discount(total_cents, percent):
    """Take `percent` off `total_cents`, rounding down."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return total_cents * (100 - percent) // 100


COUPONS = {"WELCOME10": 10, "SPRING15": 15}


def apply_coupon(total_cents, code):
    """Apply a coupon code (case-insensitive). Unknown codes raise ValueError."""
    percent = COUPONS.get(code.strip().upper())
    if percent is None:
        raise ValueError(f"unknown coupon: {code}")
    return apply_discount(total_cents, percent)


def format_money(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"
