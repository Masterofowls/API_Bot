import asyncio

import performance
from performance import (
    BatchProcessor,
    ConnectionPool,
    MemoryOptimizer,
    PerformanceCache,
)


def test_cache_returns_unexpired_value_and_expires_entries(monkeypatch):
    cache = PerformanceCache(ttl=10)
    now = [100.0]
    monkeypatch.setattr("performance.time.time", lambda: now[0])

    cache.set("a", 1)
    assert cache.get("a") == 1
    assert cache.get_stats()["total_entries"] == 1
    now[0] = 110.0
    assert cache.get("a") is None
    cache.set("b", 2)
    now[0] = 120.0
    cache.clear_expired()
    assert cache.get_stats()["total_entries"] == 0


def test_cache_helpers_separate_scanner_keys(monkeypatch):
    performance._cache = PerformanceCache(ttl=300)
    performance.set_cached_result("https://example.com", "dns", {"ip": "1.2.3.4"})
    assert performance.get_cached_result("https://example.com", "dns") == {
        "ip": "1.2.3.4"
    }
    assert performance.get_cached_result("https://example.com", "http") is None
    performance.clear_old_cache()
    assert performance.cache_key("u", "s") != performance.cache_key("u", "t")


def test_url_parse_is_cached_and_returns_parsed_parts():
    performance.cached_url_parse.cache_clear()
    parsed = performance.cached_url_parse("https://example.com:8443/path")
    assert parsed == {
        "scheme": "https",
        "netloc": "example.com:8443",
        "hostname": "example.com",
        "port": 8443,
        "path": "/path",
    }
    assert performance.cached_url_parse.cache_info().hits == 0
    performance.cached_url_parse("https://example.com:8443/path")
    assert performance.cached_url_parse.cache_info().hits == 1


def test_connection_pool_reuses_client_and_closes_it(monkeypatch):
    async def exercise():
        pool = ConnectionPool()
        first = await pool.get_client()
        assert await pool.get_client() is first
        await pool.close()
        assert first.is_closed
        await pool.close()

    class FakeClient:
        def __init__(self, **kwargs):
            self.is_closed = False

        async def aclose(self):
            self.is_closed = True

    monkeypatch.setattr(performance.httpx, "AsyncClient", FakeClient)
    asyncio.run(exercise())


def test_batch_processor_flushes_full_and_partial_batches():
    async def exercise():
        processor = BatchProcessor(batch_size=2)
        assert await processor.add("a") == []
        assert await processor.add("b") == ["a", "b"]
        await processor.add("c")
        assert await processor.flush() == ["c"]
        assert await processor.flush() == []

    asyncio.run(exercise())


def test_memory_optimizer_truncates_and_removes_raw_fields():
    assert MemoryOptimizer.truncate_html("abc", max_size=2) == "ab"
    data = {
        "raw_html": "x",
        "raw_response": "y",
        "full_headers": {},
        "long": "z" * 1001,
        "short": "ok",
    }
    assert MemoryOptimizer.compress_result(data) == {
        "long": "z" * 1000 + "...",
        "short": "ok",
    }
    assert MemoryOptimizer.compress_result("unchanged") == "unchanged"


def test_warm_up_handles_pool_errors(monkeypatch):
    async def fail():
        raise RuntimeError("offline")

    monkeypatch.setattr(performance, "get_http_client", fail)
    assert asyncio.run(performance.warm_up()) is False
