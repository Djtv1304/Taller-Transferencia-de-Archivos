from insurer_agent.utils import sha256_bytes
from insurer_agent.retry import retry_with_backoff


def test_sha256_bytes():
    assert sha256_bytes(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_retry_backoff(monkeypatch):
    calls = {"n": 0}

    class SomeError(Exception):
        pass

    @retry_with_backoff(retries=3, base=0.01, max_backoff=0.02, exceptions=(SomeError,))
    def flaky():
        calls["n"] += 1
        if calls["n"] < 2:
            raise SomeError("boom")
        return 42

    assert flaky() == 42
    assert calls["n"] == 2

