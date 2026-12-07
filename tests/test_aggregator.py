import asyncio

from aggregator import ResultAggregator


class Checker:
    def __init__(self, value):
        self.value = value

    async def check(self, url):
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


def set_checkers(aggregator, values):
    for name, value in zip(
        (
            "availability_checker",
            "dns_checker",
            "protocol_checker",
            "paywall_checker",
            "security_checker",
            "hosting_checker",
            "api_checker",
            "advertising_checker",
            "bot_protection_checker",
            "mcp_checker",
            "performance_checker",
            "seo_checker",
            "tech_stack_checker",
            "privacy_checker",
            "auth_checker",
            "database_checker",
            "cors_checker",
            "mobile_checker",
            "payment_checker",
            "redirect_checker",
            "geolocation_checker",
        ),
        values,
        strict=True,
    ):
        setattr(aggregator, name, Checker(value))


def test_scan_url_aggregates_scan_results(monkeypatch):
    import aggregator as aggregator_module

    monkeypatch.setattr(aggregator_module.config, "ENABLE_CACHING", False)
    aggregator = ResultAggregator()
    set_checkers(
        aggregator,
        [
            {"accessible": True, "status": "AVAILABLE", "response_time": 0.1},
            {"ipv4": ["192.0.2.1"], "ipv6": []},
            {"protocol": "https", "ssl_enabled": True},
            {"detected": False},
            {"status": "SECURE"},
            {"provider": "Example"},
            {"has_api": True},
            {"has_ads": False},
            {"has_protection": False},
            {"has_mcp": False},
            {"load_time": 1.0},
            {"score": 90},
            {"detected": ["Example"]},
            {"score": 80},
            {"providers": []},
            {"detected": []},
            {"enabled": False},
            {"score": 90},
            {"providers": []},
            {"has_redirects": False},
            {"ip_addresses": {}},
        ],
    )

    result = asyncio.run(aggregator.scan_url("https://example.test"))
    assert result["summary"]["accessible"] is True
    assert result["summary"]["primary_ip"] == "192.0.2.1"
    assert result["summary"]["protocol"] == "https"
    assert result["summary"]["security_status"] == "SECURE"


def test_scan_url_uses_cache_and_maps_scanner_errors(monkeypatch):
    import aggregator as aggregator_module

    monkeypatch.setattr(aggregator_module.config, "ENABLE_CACHING", True)
    monkeypatch.setattr(
        aggregator_module, "get_cached_result", lambda *args: {"cached": True}
    )
    aggregator = ResultAggregator()
    assert asyncio.run(aggregator.scan_url("https://cached.test")) == {"cached": True}

    monkeypatch.setattr(aggregator_module, "get_cached_result", lambda *args: None)
    monkeypatch.setattr(aggregator_module, "set_cached_result", lambda *args: None)
    set_checkers(aggregator, [RuntimeError("broken")] + [{} for _ in range(20)])
    result = asyncio.run(aggregator.scan_url("https://broken.test"))
    assert result["availability"] == {"status": "ERROR"}


def test_scan_url_timeout_returns_timeout_shape(monkeypatch):
    import aggregator as aggregator_module

    monkeypatch.setattr(aggregator_module.config, "ENABLE_CACHING", False)
    aggregator = ResultAggregator()

    async def slow(url):
        await asyncio.sleep(1)
        return {}

    aggregator.availability_checker = Checker(None)
    aggregator.availability_checker.check = slow
    monkeypatch.setattr(aggregator_module.config, "HTTP_TIMEOUT", 0)
    original_wait_for = asyncio.wait_for

    async def immediate_timeout(awaitable, timeout):
        if timeout == 45:
            awaitable.cancel()
            raise asyncio.TimeoutError
        return await original_wait_for(awaitable, timeout)

    monkeypatch.setattr(aggregator_module.asyncio, "wait_for", immediate_timeout)
    result = asyncio.run(aggregator.scan_url("https://slow.test"))
    assert result["status"] == "TIMEOUT"


def test_aggregator_formatters_cover_success_and_error_results():
    aggregator = ResultAggregator()
    assert "Scan failed" in aggregator.format_as_table({"error": "failed"})
    assert "Scan failed" in aggregator.format_detailed_report({"error": "failed"})
    assert aggregator.get_simple_status({"error": "failed"}) == "❌"
    assert (
        aggregator.get_simple_status(
            {
                "summary": {
                    "accessible": True,
                    "has_paywall": False,
                    "security_status": "SECURE",
                }
            }
        )
        == "🟢"
    )
    assert aggregator.get_simple_status({"summary": {"accessible": False}}) == "🔴"

    data = {
        "url": "https://example.test",
        "timestamp": "now",
        "availability": {
            "status": "AVAILABLE",
            "message": "ok",
            "response_time": 0.2,
            "status_code": 200,
            "redirects": 1,
        },
        "dns": {"ipv4": ["192.0.2.1"], "ipv6": ["::1"], "cname": "origin"},
        "protocol": {
            "protocol": "https",
            "ssl_enabled": True,
            "ssl_version": "TLS 1.3",
            "http_version": "HTTP/2",
        },
        "paywall": {"detected": True, "type": "hard", "confidence": 0.9},
        "security": {
            "status": "SECURE",
            "overall_score": 90,
            "vulnerabilities": ["none"],
            "leaked": False,
        },
        "hosting": {
            "provider": "Cloud",
            "confidence": "high",
            "server": "nginx",
            "cdn": "cdn",
            "ip_address": "192.0.2.1",
        },
        "api": {
            "has_api": True,
            "api_type": "REST",
            "confidence": "high",
            "api_docs_url": "https://example.test/docs",
            "api_endpoints": ["/api"],
        },
        "advertising": {
            "has_ads": True,
            "ad_count": 2,
            "confidence": "medium",
            "ad_networks": ["network"],
            "ad_types": ["display"],
        },
        "bot_protection": {
            "has_protection": True,
            "confidence": "medium",
            "captcha_detected": True,
            "providers": ["WAF"],
            "protection_type": ["challenge"],
        },
        "mcp": {
            "has_mcp": True,
            "confidence": "high",
            "mcp_endpoint": "/mcp",
            "mcp_version": "1",
            "capabilities": ["tools"],
        },
        "performance": {
            "load_time": 0.2,
            "ttfb": 0.1,
            "rating": "good",
            "response_size": 1024,
        },
        "seo": {
            "score": 90,
            "title": "Title",
            "description": "Description",
            "has_sitemap": True,
            "has_robots": True,
            "headings": {"h1": 1, "h2": 2},
        },
        "tech_stack": {
            "detected": ["Python"],
            "cms": "CMS",
            "server": "server",
            "frameworks": ["Framework"],
        },
        "privacy": {
            "score": 90,
            "has_privacy_policy": True,
            "has_cookie_consent": True,
            "gdpr_compliant": True,
            "tracking_count": 1,
        },
        "auth": {"providers": ["OAuth"], "has_oauth": True, "has_sso": True},
        "database": {"detected": ["PostgreSQL"]},
        "cors": {
            "enabled": True,
            "allow_origin": "https://example.test",
            "security_level": "strict",
            "methods": ["GET"],
        },
        "mobile": {
            "score": 90,
            "responsive": True,
            "has_viewport": True,
            "has_amp": True,
        },
        "payment": {"providers": ["Stripe"], "has_cart": True, "has_checkout": True},
    }
    assert "HTTP Status" in aggregator.format_as_table(data)
    assert "Redirects" in aggregator.format_as_table(data)
    report = aggregator.format_detailed_report(data)
    assert "https://example.test" in report
    assert "Breach databases" not in report
    assert "PostgreSQL" in report
