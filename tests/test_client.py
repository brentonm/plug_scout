import io
import json
import urllib.error
import pytest
from plugcamper.client import Client, Blocked


class FakeLimiter:
    def __init__(self):
        self.calls = 0

    def wait(self):
        self.calls += 1


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener_ok(body):
    seen = []

    def opener(req, timeout=None):
        seen.append(req)
        return FakeResp(json.dumps(body).encode())

    opener.seen = seen
    return opener


def opener_http(code):
    def opener(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(b""))
    return opener


def test_second_get_uses_cache(tmp_path):
    lim, op = FakeLimiter(), opener_ok({"a": 1})
    c = Client(str(tmp_path), lim, opener=op)
    assert c.get_json("http://x/1") == {"a": 1}
    assert c.get_json("http://x/1") == {"a": 1}
    assert lim.calls == 1 and len(op.seen) == 1


def test_403_raises_blocked_and_is_not_cached(tmp_path):
    c = Client(str(tmp_path), FakeLimiter(), opener=opener_http(403))
    with pytest.raises(Blocked):
        c.get_json("http://x/1")
    assert list(tmp_path.iterdir()) == []


def test_429_raises_blocked(tmp_path):
    c = Client(str(tmp_path), FakeLimiter(), opener=opener_http(429))
    with pytest.raises(Blocked):
        c.get_json("http://x/1")


def test_500_raises_runtimeerror_not_cached(tmp_path):
    c = Client(str(tmp_path), FakeLimiter(), opener=opener_http(500))
    with pytest.raises(RuntimeError) as e:
        c.get_json("http://x/1")
    assert "500" in str(e.value) and "http://x/1" in str(e.value)
    assert list(tmp_path.iterdir()) == []


def test_default_user_agent_header_sent(tmp_path):
    op = opener_ok({})
    Client(str(tmp_path), FakeLimiter(), opener=op).get_json("http://x/1", headers={"apikey": "k"})
    req = op.seen[0]
    assert req.get_header("User-agent") == "Mozilla/5.0 (personal research)"
    assert req.get_header("Apikey") == "k"


def test_block_is_recorded_on_limiter(tmp_path):
    class L(FakeLimiter):
        blocked = 0

        def record_block(self):
            self.blocked += 1

    lim = L()
    c = Client(str(tmp_path), lim, opener=opener_http(429))
    with pytest.raises(Blocked):
        c.get_json("http://x/1")
    assert lim.blocked == 1
