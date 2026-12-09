"""Runtime configuration."""

import os


def payment_api_key():
    """The payment provider key. It must be supplied by the environment."""
    key = os.environ.get("PAYMENT_API_KEY")
    if not key:
        raise RuntimeError("PAYMENT_API_KEY is not set")
    return key
