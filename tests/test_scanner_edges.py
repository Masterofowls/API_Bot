import asyncio
import socket
import ssl
from datetime import timedelta

import dns.resolver
import httpx
import pytest

from scanners import (
    AdvertisingChecker,
    APIChecker,
    AuthChecker,
    AvailabilityChecker,
    BotProtectionChecker,
    CORSChecker,
    DatabaseChecker,
    DNSChecker,
    GeolocationChecker,
    HostingChecker,
    MCPChecker,
    MobileChecker,
    PaymentChecker,
    PaywallChecker,
    PerformanceChecker,
    PrivacyChecker,
    ProtocolChecker,
    RedirectChecker,
    SecurityChecker,
    SEOChecker,
    TechStackChecker,
)

DEFAULT_ASYNC_CLIENT = httpx.AsyncClient


def install_transport(monkeypatch, handler):
    transport = httpx.MockTransport(handler)

    def create_client(*args, **kwargs):
        return DEFAULT_ASYNC_CLIENT(*args, transport=transport, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", create_client)


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (401, "AUTH_REQUIRED"),
        (403, "IP_BLOCKED"),
        (451, "REGION_BLOCKED"),
        (503, "UNAVAILABLE"),
        (404, "UNAVAILABLE"),
    ],
)
def test_availability_maps_http_statuses(monkeypatch, status_code, expected):
    def respond(request):
        response = httpx.Response(status_code, request=request)
        response.elapsed = timedelta(milliseconds=5)
        return response

    install_transport(monkeypatch, respond)
    result = asyncio.run(AvailabilityChecker().check("https://example.test"))
    assert result["status"] == expected


def test_availability_falls_back_to_get_and_handles_timeout(monkeypatch):
    def head_failure_then_auth(request):
        if request.method == "HEAD":
            raise httpx.ConnectError("HEAD not supported", request=request)
        response = httpx.Response(401, request=request)
        response.elapsed = timedelta(milliseconds=1)
        return response

    install_transport(monkeypatch, head_failure_then_auth)
    result = asyncio.run(AvailabilityChecker().check("example.test"))
    assert result["status"] == "AUTH_REQUIRED"

    def timeout(request):
        raise httpx.ReadTimeout("slow", request=request)

    install_transport(monkeypatch, timeout)
    result = asyncio.run(AvailabilityChecker().check("https://slow.test"))
    assert result["status"] == "TIMEOUT"


def test_availability_checks_multiple_methods_and_records_failures(monkeypatch):
    def respond(request):
        if request.method == "OPTIONS":
            raise httpx.ConnectError("unavailable", request=request)
        return httpx.Response(204, request=request)

    install_transport(monkeypatch, respond)
    results = asyncio.run(
        AvailabilityChecker().check_multiple_methods("https://example.test")
    )
    assert results["HEAD"]["success"] is True
    assert results["GET"]["status_code"] == 204
    assert results["OPTIONS"]["success"] is False
    assert results["OPTIONS"]["error"] == "unavailable"


def test_paywall_classifies_hard_soft_metered_and_empty_content(monkeypatch):
    def respond(request):
        if request.url.path == "/payment":
            return httpx.Response(402, request=request)
        if request.url.path == "/register":
            return httpx.Response(
                200, text="<form class='signup'>Register now</form>", request=request
            )
        if request.url.path == "/metered":
            return httpx.Response(
                200, text="Subscribe now. 3 free articles remaining", request=request
            )
        return httpx.Response(200, text="ok", request=request)

    install_transport(monkeypatch, respond)

    async def exercise():
        checker = PaywallChecker()
        return (
            await checker.check("https://example.test/payment"),
            await checker.check("https://example.test/register"),
            await checker.check("https://example.test/metered"),
            await checker.check("https://example.test/empty"),
        )

    hard, soft, metered, empty = asyncio.run(exercise())
    assert hard["type"] == "hard"
    assert hard["confidence"] == 1.0
    assert soft["type"] == "soft"
    assert metered["type"] == "metered"
    assert empty["confidence"] == 0.3
    assert empty["detected"] is False


def test_paywall_agent_comparison_and_network_errors(monkeypatch):
    def respond(request):
        length = 20 if "bot" not in request.headers["user-agent"].lower() else 80
        return httpx.Response(200, text="x" * length, request=request)

    install_transport(monkeypatch, respond)
    checker = PaywallChecker()
    result = asyncio.run(checker.check_with_different_agents("https://example.test"))
    assert result["bot_advantage"] is True

    def fail(request):
        raise httpx.ConnectError("offline", request=request)

    install_transport(monkeypatch, fail)
    result = asyncio.run(checker.check("https://offline.test"))
    assert result["status"] == "ERROR"
    assert "offline" in result["message"]
    result = asyncio.run(checker.check_with_different_agents("https://offline.test"))
    assert result["bot_advantage"] is False


def test_dns_checker_handles_empty_domains_dns_errors_and_reverse_failures(monkeypatch):
    checker = DNSChecker()
    empty = asyncio.run(checker.check(""))
    assert empty["status"] == "ERROR"
    assert empty["error"] == "Invalid hostname"

    monkeypatch.setattr(
        checker.resolver,
        "resolve",
        lambda hostname, record: (_ for _ in ()).throw(RuntimeError("resolver failed")),
    )
    no_records = asyncio.run(checker.check("https://empty.test"))
    assert no_records["status"] == "NO_RECORDS"

    monkeypatch.setattr(
        checker.resolver,
        "resolve",
        lambda hostname, record: (_ for _ in ()).throw(dns.resolver.NXDOMAIN()),
    )
    dnssec = asyncio.run(checker.check_dnssec("missing.test"))
    assert dnssec == {"enabled": False, "keys_found": 0}

    monkeypatch.setattr(
        socket,
        "gethostbyaddr",
        lambda ip: (_ for _ in ()).throw(OSError("not found")),
    )
    assert asyncio.run(checker.reverse_dns_lookup("192.0.2.1")) is None


def test_mcp_manifest_and_page_detection_paths(monkeypatch):
    def manifest(request):
        if request.url.path == "/.well-known/mcp":
            return httpx.Response(
                200,
                json={
                    "protocol": "MCP",
                    "version": "1.0",
                    "capabilities": {"tools": True, "resources": True},
                },
                headers={"content-type": "application/json"},
                request=request,
            )
        return httpx.Response(404, request=request)

    install_transport(monkeypatch, manifest)
    result = asyncio.run(MCPChecker().check("https://example.test"))
    assert result["has_mcp"] is True
    assert result["confidence"] == "high"
    assert set(result["capabilities"]) == {"tools", "resources"}

    def page(request):
        if request.url.path in ("", "/"):
            return httpx.Response(
                200,
                text=(
                    '<a href="/model-context">Model Context</a>'
                    '<meta name="mcp-server" content="enabled">'
                    "Model Context Protocol"
                ),
                request=request,
            )
        return httpx.Response(404, request=request)

    install_transport(monkeypatch, page)
    result = asyncio.run(MCPChecker().check("https://page.test"))
    assert result["has_mcp"] is True
    assert result["confidence"] == "medium"
    assert result["mcp_endpoint"] == "/model-context"
    assert any("Meta tag" in detail for detail in result["details"])


def test_protocol_ssl_error_handling_and_http_error(monkeypatch):
    checker = ProtocolChecker()
    monkeypatch.setattr(
        "scanners.protocol_checker.socket.create_connection",
        lambda *args, **kwargs: (_ for _ in ()).throw(ssl.SSLError("bad certificate")),
    )
    ssl_result = asyncio.run(checker._check_ssl("example.test"))
    assert ssl_result["ssl_valid"] is False
    assert "SSL Error" in ssl_result["ssl_errors"][0]

    monkeypatch.setattr(
        "scanners.protocol_checker.socket.create_connection",
        lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError()),
    )
    ssl_result = asyncio.run(checker._check_ssl("example.test"))
    assert ssl_result["ssl_errors"] == ["SSL connection timeout"]

    def fail(request):
        raise httpx.ConnectError("offline", request=request)

    install_transport(monkeypatch, fail)
    result = asyncio.run(checker.check("http://example.test"))
    assert result["status"] == "ERROR"

    assert checker._classify_protocol("custom") == "Unknown"
    assert asyncio.run(checker.check_security_headers({}))["grade"] == "F"


@pytest.mark.parametrize(
    "checker_type",
    [
        AvailabilityChecker,
        ProtocolChecker,
        PaywallChecker,
        SecurityChecker,
        HostingChecker,
        APIChecker,
        AdvertisingChecker,
        BotProtectionChecker,
        MCPChecker,
        PerformanceChecker,
        SEOChecker,
        TechStackChecker,
        PrivacyChecker,
        AuthChecker,
        DatabaseChecker,
        CORSChecker,
        MobileChecker,
        PaymentChecker,
        RedirectChecker,
        GeolocationChecker,
    ],
)
def test_http_scanners_handle_connection_failures(monkeypatch, checker_type):
    def fail(request):
        raise httpx.ConnectError("offline", request=request)

    install_transport(monkeypatch, fail)
    monkeypatch.setattr(socket, "gethostbyname", lambda hostname: "192.0.2.1")
    result = asyncio.run(checker_type().check("http://example.test"))
    assert isinstance(result, dict)
