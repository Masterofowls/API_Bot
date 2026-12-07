import asyncio

import httpx
import pytest

from keep_alive_pinger import KeepAlivePinger


def test_ping_success_and_http_failure(monkeypatch, capsys):
    class Response:
        def __init__(self, status_code):
            self.status_code = status_code

        def json(self):
            return {"uptime_formatted": "1m"}

    class Client:
        def __init__(self, response):
            self.response = response

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return self.response

    responses = iter([Response(200), Response(503)])
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: Client(next(responses)))
    pinger = KeepAlivePinger("https://bot.test")
    assert asyncio.run(pinger.ping()) is True
    assert "Bot uptime: 1m" in capsys.readouterr().out
    assert asyncio.run(pinger.ping()) is False
    assert "returned 503" in capsys.readouterr().out


def test_ping_handles_request_exception(monkeypatch, capsys):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: Client())
    assert asyncio.run(KeepAlivePinger("https://bot.test").ping()) is False
    assert "offline" in capsys.readouterr().out


def test_run_prints_statistics_and_stops_cleanly(monkeypatch, capsys):
    async def interrupt_after_one_ping(_interval):
        raise KeyboardInterrupt

    monkeypatch.setattr("keep_alive_pinger.asyncio.sleep", interrupt_after_one_ping)
    pinger = KeepAlivePinger("https://bot.test", interval=1)

    async def successful_ping():
        return True

    monkeypatch.setattr(pinger, "ping", successful_ping)
    with pytest.raises(SystemExit) as exc:
        asyncio.run(pinger.run())
    assert exc.value.code == 0
    assert pinger.ping_count == 1
    assert pinger.success_count == 1
    assert "Keep-Alive Pinger Stopped" in capsys.readouterr().out


def test_run_reports_stats_every_ten_pings(monkeypatch, capsys):
    pinger = KeepAlivePinger("https://bot.test", interval=0)

    async def alternating_ping():
        return pinger.ping_count % 2 == 0

    async def stop_after_ten(_interval):
        if pinger.ping_count == 10:
            raise KeyboardInterrupt

    monkeypatch.setattr(pinger, "ping", alternating_ping)
    monkeypatch.setattr("keep_alive_pinger.asyncio.sleep", stop_after_ten)
    with pytest.raises(SystemExit) as exc:
        asyncio.run(pinger.run())

    assert exc.value.code == 0
    assert pinger.ping_count == 10
    assert pinger.success_count == 5
    assert pinger.fail_count == 5
    assert "Success rate: 50.0%" in capsys.readouterr().out


def test_main_starts_the_configured_pinger(monkeypatch):
    import keep_alive_pinger

    started = []

    class Pinger:
        def __init__(self, url, interval):
            started.append((url, interval))

        async def run(self):
            started.append("running")

    monkeypatch.setattr(keep_alive_pinger, "KeepAlivePinger", Pinger)
    asyncio.run(keep_alive_pinger.main())
    assert started == [
        (keep_alive_pinger.BOT_URL, keep_alive_pinger.PING_INTERVAL),
        "running",
    ]
