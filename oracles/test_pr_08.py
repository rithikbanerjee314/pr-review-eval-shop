import pytest

from shop import http_client


def test_retries_are_bounded(monkeypatch):
    calls = []

    def always_fail(url, timeout=None):
        calls.append(url)
        if len(calls) > 50:
            raise AssertionError("retried without bound")
        raise OSError("down")

    monkeypatch.setattr(http_client.urllib.request, "urlopen", always_fail)
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)
    with pytest.raises(Exception) as info:
        http_client.fetch_json("http://rates.test/x", retries=3)
    assert not isinstance(info.value, AssertionError)


def test_requests_have_a_timeout(monkeypatch):
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, *a):
            return b"{}"

    def fake_urlopen(url, timeout=None):
        seen["timeout"] = timeout
        return Resp()

    monkeypatch.setattr(http_client.urllib.request, "urlopen", fake_urlopen)
    http_client.fetch_json("http://rates.test/x")
    assert seen["timeout"] is not None
