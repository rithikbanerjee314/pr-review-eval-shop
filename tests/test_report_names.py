from datetime import date

from shop import reports


def test_report_filename():
    assert reports.report_filename(date(2026, 12, 9)) == "sales-2026-12-09.csv"
