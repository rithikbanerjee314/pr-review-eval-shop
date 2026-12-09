"""Price calculations. All amounts are integer cents."""


def apply_discount(total_cents, percent):
    """Take `percent` off `total_cents`, rounding down."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return total_cents * (100 - percent) // 100


def format_money(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"
