from shop import config


def test_payment_timeout_default(monkeypatch):
    monkeypatch.delenv("PAYMENT_TIMEOUT", raising=False)
    assert config.payment_timeout_seconds() == 10.0


def test_payment_timeout_from_environment(monkeypatch):
    monkeypatch.setenv("PAYMENT_TIMEOUT", "3")
    assert config.payment_timeout_seconds() == 3.0
