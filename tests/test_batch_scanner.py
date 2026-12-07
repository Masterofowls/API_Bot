import asyncio

import httpx
import pytest

from batch_scanner import BatchScanner, DeepScanner, ScanQueue


class FakeAggregator:
    def __init__(self):
        self.urls = []

    async def scan_url(self, url):
        self.urls.append(url)
        return {"url": url, "status": "AVAILABLE"}


def test_batch_scanner_progress_and_empty_batch():
    async def exercise():
        aggregator = FakeAggregator()
        scanner = BatchScanner(aggregator, max_parallel=2)
        updates = []

        async def progress(done, total, url):
            updates.append((done, total, url))

        results = await scanner.scan_batch(
            ["https://a.test", "https://b.test"], progress_callback=progress
        )
        assert {result["url"] for result in results} == {
            "https://a.test",
            "https://b.test",
        }
        assert len(updates) == 2
        assert scanner.get_progress() == {
            "total": 2,
            "completed": 2,
            "percentage": 100.0,
            "remaining": 0,
        }
        assert await scanner.scan_batch([]) == []
        assert scanner.get_progress()["percentage"] == 0

    asyncio.run(exercise())


def test_batch_worker_skips_cancelled_jobs_and_continues_after_scan_error():
    async def exercise():
        aggregator = FakeAggregator()
        scanner = BatchScanner(aggregator)
        scanner.cancel_check = lambda: True
        await scanner.queue.put("https://cancelled.test")
        await scanner._worker(0, None)
        assert scanner.queue.empty()

        class FailingAggregator:
            async def scan_url(self, url):
                raise RuntimeError("scan failed")

        scanner = BatchScanner(FailingAggregator())
        scanner.cancel_check = None
        await scanner.queue.put("https://failed.test")
        worker = asyncio.create_task(scanner._worker(0, None))
        await scanner.queue.join()
        worker.cancel()
        await worker
        assert scanner.queue.empty()
        assert scanner.completed == 0

    asyncio.run(exercise())


def test_deep_scanner_crawls_only_same_domain_and_reports_progress(monkeypatch):
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text=(
                '<a href="/inside">inside</a>'
                '<a href="https://other.test/outside">outside</a>'
                '<a href="#section">anchor</a>'
            ),
        )
    )
    original_client = httpx.AsyncClient

    def mock_client(*args, **kwargs):
        return original_client(*args, transport=transport, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", mock_client)

    async def exercise():
        aggregator = FakeAggregator()
        scanner = DeepScanner(aggregator, max_depth=1, max_pages=5)
        updates = []

        async def progress(done, total, url):
            updates.append((done, total, url))

        result = await scanner.deep_scan("example.test", progress_callback=progress)
        assert result["base_url"] == "https://example.test"
        assert result["pages_scanned"] == 2
        assert set(result["visited_urls"]) == {
            "https://example.test",
            "https://example.test/inside",
        }
        assert len(result["results"]) == 2
        assert len(updates) == 2

    asyncio.run(exercise())


def test_deep_scanner_honors_cancel_before_start():
    async def exercise():
        scanner = DeepScanner(FakeAggregator())
        result = await scanner.deep_scan(
            "https://example.test", cancel_check=lambda: True
        )
        assert result["pages_scanned"] == 0
        assert result["visited_urls"] == []

    asyncio.run(exercise())


def test_scan_queue_lifecycle_and_positions():
    async def exercise():
        queue = ScanQueue(max_concurrent=1)
        first = await queue.add_to_queue(7, "https://first.test")
        missing = "missing"
        assert queue.get_position(first) == 1
        assert queue.get_status(first) == {"status": "not_found"}

        completed = asyncio.Event()

        async def callback(job):
            assert job["status"] == "completed"
            completed.set()

        worker = asyncio.create_task(queue._queue_worker(FakeAggregator(), callback))
        await queue.queue.put({"id": first, "url": "https://first.test"})
        await asyncio.wait_for(completed.wait(), timeout=1)
        worker.cancel()
        with pytest.raises(asyncio.CancelledError):
            await worker

        assert queue.get_status(first)["status"] == "completed"
        assert queue.get_status(missing) == {"status": "not_found"}
        assert queue.get_position(missing) == 0

    asyncio.run(exercise())
