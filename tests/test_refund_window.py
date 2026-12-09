from datetime import datetime, timedelta, timezone

from shop import orders

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def order_placed_at(placed):
    return {"created_at": placed.isoformat(), "refunded": 0}


def test_short_window():
    order = order_placed_at(NOW)
    assert orders.can_refund(order, now=NOW + timedelta(days=2), window_days=5)
    assert not orders.can_refund(order, now=NOW + timedelta(days=9), window_days=5)
