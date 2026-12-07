import asyncio

from aiohttp.test_utils import TestClient, TestServer

import config
import log_server
from log_server import LogServer


def test_log_server_http_routes_and_log_download(tmp_path, monkeypatch):
    log_path = tmp_path / "bot.log"
    monkeypatch.setattr(config, "LOG_FILE", str(log_path))
    server = LogServer(port=12345)

    async def exercise():
        async with TestClient(TestServer(server.app)) as client:
            index = await client.get("/")
            assert index.status == 200
            assert "Telegram Bot - Live Logs" in await index.text()

            logs = await client.get("/logs")
            assert (await logs.json())["logs"] == ["No logs available yet"]

            ping = await client.get("/ping")
            assert await ping.text() == "pong"

            health = await client.get("/health")
            health_json = await health.json()
            assert health_json["status"] == "healthy"
            assert health_json["ping_count"] == 1
            assert health_json["uptime_formatted"].endswith("s")

            webapp = await client.get("/webapp")
            assert webapp.status == 200
            assert webapp.headers["X-Frame-Options"] == "ALLOWALL"

            warmup = await client.get("/warmup")
            assert warmup.status == 200
            assert (await warmup.json())["warmed"] is True

            log_path.write_text("line\n" * 510, encoding="utf-8")
            latest = await client.get("/logs")
            latest_json = await latest.json()
            assert latest_json["total"] == 500
            assert len(latest_json["logs"]) == 500

            download = await client.get("/logs?download=1")
            assert download.headers["Content-Disposition"].startswith("attachment;")
            assert len(await download.text()) == len("line\n" * 510)

    asyncio.run(exercise())


def test_log_server_handles_log_and_webapp_file_errors(tmp_path, monkeypatch):
    log_path = tmp_path / "not-a-file"
    log_path.mkdir()
    monkeypatch.setattr(config, "LOG_FILE", str(log_path))
    monkeypatch.setattr(log_server, "__file__", str(tmp_path / "server.py"))
    (tmp_path / "webapp").mkdir()
    (tmp_path / "webapp" / "scanner.html").mkdir()
    server = LogServer(port=12345)

    async def exercise():
        async with TestClient(TestServer(server.app)) as client:
            logs = await client.get("/logs")
            assert "error" in await logs.json()
            webapp = await client.get("/webapp")
            assert webapp.status == 500
            assert "Error loading Web App" in await webapp.text()

    asyncio.run(exercise())


def test_webapp_missing_file_and_health_ping_logging(tmp_path, monkeypatch):
    monkeypatch.setattr(log_server, "__file__", str(tmp_path / "server.py"))
    server = LogServer(port=12345)
    server.ping_count = 9

    async def exercise():
        async with TestClient(TestServer(server.app)) as client:
            missing = await client.get("/webapp")
            assert missing.status == 404

            health = await client.get("/health")
            assert (await health.json())["ping_count"] == 10

    asyncio.run(exercise())


def test_format_uptime_and_start(monkeypatch):
    server = LogServer(port=12345)
    assert server._format_uptime(0) == "0s"
    assert server._format_uptime(90061) == "1d 1h 1m 1s"

    class FakeRunner:
        def __init__(self, app):
            self.app = app

        async def setup(self):
            self.ready = True

    class FakeSite:
        def __init__(self, runner, host, port):
            self.runner = runner
            self.host = host
            self.port = port

        async def start(self):
            self.started = True

    monkeypatch.setattr(log_server.web, "AppRunner", FakeRunner)
    monkeypatch.setattr(log_server.web, "TCPSite", FakeSite)
    runner = asyncio.run(server.start())
    assert runner.ready is True
