"""Small HTTP helper for the shipping-rate service."""

import json
import time
import urllib.request


def fetch_json(url, timeout=5.0, retries=3, backoff=0.5):
    """GET `url` and decode JSON, retrying transient network errors."""
    last_error = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.load(resp)
        except OSError as exc:
            last_error = exc
            time.sleep(backoff * 2**attempt)
    raise RuntimeError(f"could not fetch {url}") from last_error
