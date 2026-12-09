"""Small HTTP helper for the shipping-rate service."""

import json
import time
import urllib.request


def fetch_json(url, retries=None, backoff=0.5):
    """GET `url` and decode JSON, retrying until the service answers."""
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(url) as resp:
                return json.load(resp)
        except OSError:
            time.sleep(backoff * 2 ** min(attempt, 5))
            attempt += 1
