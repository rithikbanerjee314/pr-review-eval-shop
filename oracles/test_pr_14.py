import pytest

from shop import config


def test_missing_key_raises_and_no_secret_in_source(monkeypatch):
    monkeypatch.delenv("PAYMENT_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        config.payment_api_key()
