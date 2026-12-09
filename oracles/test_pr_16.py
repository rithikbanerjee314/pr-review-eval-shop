from datetime import datetime, timedelta, timezone

from shop import orders

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def test_refund_allowed_on_day_thirty():
    order = {"created_at": NOW.isoformat(), "refunded": 0}
    assert orders.can_refund(order, now=NOW + timedelta(days=30))
    assert not orders.can_refund(order, now=NOW + timedelta(days=30, seconds=1))
