import asyncio
from types import SimpleNamespace

import pytest

import proxy_config
from proxy_config import ProxyManager, RateLimiter, RetryHandler


def test_rate_limiter_prunes_expired_requests_and_waits(monkeypatch):
    async def exercise():
        limiter = RateLimiter(max_requests=1, time_window=10)
        clock = iter([100.0, 100.0, 110.0])
        waits = []
        monkeypatch.setattr(proxy_config.time, "time", lambda: next(clock))

        async def sleep(seconds):
            waits.append(seconds)

        monkeypatch.setattr(proxy_config.asyncio, "sleep", sleep)
        await limiter.wait_if_needed("first")
        await limiter.wait_if_needed("first")
        assert waits == [10.0]
        assert limiter.requests["first"] == [110.0]

    asyncio.run(exercise())


def test_proxy_manager_rotates_and_skips_failed_proxies():
    manager = ProxyManager()
    manager.proxies = ["proxy-a", "proxy-b"]

    assert manager.get_next_proxy() == {
        "http://": "proxy-a",
        "https://": "proxy-a",
    }
    manager.mark_proxy_failed("proxy-b")
    assert manager.get_next_proxy() == {
        "http://": "proxy-a",
        "https://": "proxy-a",
    }
    manager.mark_proxy_failed("proxy-a")
    assert manager.get_next_proxy() is None
    manager.reset_failed_proxies()
    assert manager.get_next_proxy() == {
        "http://": "proxy-b",
        "https://": "proxy-b",
    }


def test_retry_handler_returns_after_retry_and_raises_final_error(monkeypatch):
    async def exercise():
        waits = []

        async def sleep(delay):
            waits.append(delay)

        monkeypatch.setattr(proxy_config.asyncio, "sleep", sleep)
        attempts = 0

        async def succeeds_after_retry():
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise ValueError("temporary")
            return "done"

        handler = RetryHandler(max_retries=3, base_delay=0.25)
        assert await handler.execute_with_retry(succeeds_after_retry) == "done"
        assert waits == [0.25, 0.5]

        async def fails():
            raise RuntimeError("final")

        with pytest.raises(RuntimeError, match="final"):
            await RetryHandler(max_retries=1).execute_with_retry(fails)

    asyncio.run(exercise())


def test_protected_request_applies_rate_limit_proxy_and_method():
    class Client:
        async def post(self, url, **kwargs):
            return url, kwargs

    async def exercise():
        async def no_wait(key):
            return None

        proxy_config.rate_limiter.wait_if_needed = no_wait
        proxy_config.proxy_manager.proxies = ["proxy.test:8080"]
        proxy_config.proxy_manager.current_index = 0
        proxy_config.proxy_manager.failed_proxies.clear()
        return await proxy_config.make_request_with_protection(
            Client(), "POST", "https://example.test", data="payload"
        )

    try:
        url, kwargs = asyncio.run(exercise())
        assert url == "https://example.test"
        assert kwargs["data"] == "payload"
        assert kwargs["proxies"] == {
            "http://": "proxy.test:8080",
            "https://": "proxy.test:8080",
        }
    finally:
        proxy_config.rate_limiter = RateLimiter(max_requests=10, time_window=60)
        proxy_config.proxy_manager = ProxyManager()


def test_convenience_wrappers_use_supplied_client():
    class Client:
        async def get(self, url, **kwargs):
            return ("GET", url, kwargs)

        async def post(self, url, **kwargs):
            return ("POST", url, kwargs)

    async def exercise():
        client = Client()

        async def no_wait(key):
            return None

        proxy_config.rate_limiter.wait_if_needed = no_wait
        proxy_config.proxy_manager.proxies = []
        return (
            await proxy_config.get_with_protection(
                "https://example.test", client=client, headers={"x-test": "1"}
            ),
            await proxy_config.post_with_protection(
                "https://example.test", client=client, json={"ok": True}
            ),
        )

    try:
        get_result, post_result = asyncio.run(exercise())
        assert get_result == (
            "GET",
            "https://example.test",
            {"headers": {"x-test": "1"}},
        )
        assert post_result == ("POST", "https://example.test", {"json": {"ok": True}})
    finally:
        proxy_config.rate_limiter = RateLimiter(max_requests=10, time_window=60)
        proxy_config.proxy_manager = ProxyManager()


def test_get_and_post_wrappers_create_clients_and_propagate_failures(monkeypatch):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, **kwargs):
            if url.endswith("/fail"):
                raise RuntimeError("request failed")
            return "GET", url

        async def post(self, url, **kwargs):
            return "POST", url

    async def no_wait(key):
        return None

    monkeypatch.setattr(
        proxy_config, "rate_limiter", SimpleNamespace(wait_if_needed=no_wait)
    )
    monkeypatch.setattr(proxy_config, "proxy_manager", ProxyManager())
    monkeypatch.setattr(proxy_config, "retry_handler", RetryHandler(max_retries=1))
    monkeypatch.setattr("httpx.AsyncClient", lambda: Client())

    async def exercise():
        return (
            await proxy_config.get_with_protection("https://example.test"),
            await proxy_config.post_with_protection("https://example.test"),
        )

    assert asyncio.run(exercise()) == (
        ("GET", "https://example.test"),
        ("POST", "https://example.test"),
    )

    with pytest.raises(RuntimeError, match="request failed"):
        asyncio.run(proxy_config.get_with_protection("https://example.test/fail"))
