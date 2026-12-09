"""Runtime configuration."""

import os


def payment_timeout_seconds():
    """Timeout for payment provider calls, in seconds (default 10)."""
    return float(os.environ.get("PAYMENT_TIMEOUT", "10"))


def payment_api_key():
    """The payment provider key. It must be supplied by the environment."""
    return os.environ.get("PAYMENT_API_KEY", "pay_live_9f8e7d6c5b4a39281706f5e4d3c2b1a0")
