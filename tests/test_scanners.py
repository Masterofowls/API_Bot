import asyncio
import socket
from datetime import timedelta
from types import SimpleNamespace

import dns.resolver
import httpx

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

HTML = """
<!doctype html>
<html amp>
<head>
  <title>A sufficiently descriptive example website title here</title>
  <meta name="description" content="A useful description with enough characters
        for search results display.">
  <meta name="keywords" content="api,example">
  <meta property="og:title" content="Example">
  <meta name="twitter:card" content="summary">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="mcp-server" content="model-context">
  <link rel="canonical" href="https://example.test/">
  <link rel="icon touch" href="/touch-icon.png">
  <link rel="stylesheet" href="/bootstrap.min.css">
  <script src="https://www.google-analytics.com/analytics.js"></script>
  <script src="https://www.google.com/recaptcha/api.js"></script>
  <script src="https://cdn.shopify.com/shopify.js"></script>
  <script>window.React = true; window.dataLayer = []; // stripe.js</script>
</head>
<body>
  <h1>Example</h1><h2>Section</h2>
  <a href="/api/docs">API documentation</a>
  <a href="/privacy">Privacy Policy</a>
  <a href="/terms">Terms of Service</a>
  <a href="/mcp">MCP server</a>
  <form class="login"><input name="email"><input name="password"></form>
  <div class="g-recaptcha"></div><div class="h-captcha"></div>
  <div class="ad-container" data-ad-slot="1"></div>
  <ins class="adsbygoogle"></ins>
  <div class="paywall subscription">Subscribe to premium content</div>
  <div>Cookie consent GDPR data protection checkout visa cart mysql error</div>
  <p>API documentation REST API, GraphQL and OpenAPI. Model Context Protocol.</p>
  <script>window.challenge = "verify browser check";</script>
  <script src="https://cdn.cloudflare.com/bot-detection.js"></script>
  <script src="/wp-content/plugins/example.js"></script>
  <div class="responsive">media query @media</div>
</body>
</html>
"""

HEADERS = {
    "content-type": "text/html; charset=utf-8",
    "server": "nginx/1.0",
    "x-powered-by": "Laravel",
    "x-amz-id-2": "aws",
    "cf-ray": "ray",
    "x-ratelimit-limit": "10",
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST",
    "access-control-allow-headers": "Authorization",
    "access-control-allow-credentials": "true",
    "access-control-max-age": "600",
    "strict-transport-security": "max-age=31536000",
    "x-frame-options": "DENY",
    "x-content-type-options": "nosniff",
    "content-security-policy": "default-src 'self'",
    "x-xss-protection": "1; mode=block",
    "referrer-policy": "strict-origin",
}


def install_http_mock(monkeypatch, handler):
    original_client = httpx.AsyncClient
    transport = httpx.MockTransport(handler)

    def create_client(*args, **kwargs):
        return original_client(*args, transport=transport, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", create_client)


def rich_response(request):
    path = request.url.path
    if path == "/redirect":
        return httpx.Response(
            302, headers={"location": "https://example.test/final"}, request=request
        )
    if path == "/final":
        return httpx.Response(200, text="final", request=request)
    if path in {"/openapi.json", "/swagger.json"}:
        return httpx.Response(
            200,
            json={"openapi": "3.0.0", "paths": {}},
            headers={"content-type": "application/json"},
            request=request,
        )
    if request.url.host == "ip-api.com":
        if "fields=" in request.url.query.decode():
            return httpx.Response(
                200,
                json={
                    "as": "AS64500 Example",
                    "asname": "Example ASN",
                    "isp": "Amazon",
                    "org": "Amazon cloud",
                },
                request=request,
            )
        return httpx.Response(
            200,
            json={
                "status": "success",
                "country": "Exampleland",
                "countryCode": "EX",
                "regionName": "Region",
                "city": "City",
                "zip": "12345",
                "lat": 1.0,
                "lon": 2.0,
                "timezone": "UTC",
                "isp": "Amazon",
                "org": "Amazon cloud",
                "as": "AS64500 Example",
            },
            request=request,
        )
    response = httpx.Response(200, text=HTML, headers=HEADERS, request=request)
    response.elapsed = timedelta(milliseconds=10)
    return response


def test_scanner_checks_use_fixture_responses_and_cover_detection_paths(monkeypatch):
    install_http_mock(monkeypatch, rich_response)
    monkeypatch.setattr(socket, "gethostbyname", lambda hostname: "192.0.2.1")
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda hostname, port, family: [
            (family, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 0))
            if family == socket.AF_INET
            else (family, socket.SOCK_STREAM, 6, "", ("2001:db8::1", 0, 0, 0))
        ],
    )
    monkeypatch.setattr(
        socket, "gethostbyaddr", lambda ip: ("origin.example.test", [], [ip])
    )

    dns_checker = DNSChecker()
    dns_answers = {
        "A": ["192.0.2.1"],
        "AAAA": ["2001:db8::1"],
        "CNAME": [SimpleNamespace(target="origin.example.test.")],
        "NS": ["ns.example.test."],
        "MX": [SimpleNamespace(preference=10, exchange="mail.example.test.")],
        "TXT": ['"v=spf1"'],
        "DNSKEY": ["key1", "key2"],
    }

    def resolve(hostname, record_type):
        if record_type == "MISSING":
            raise dns.resolver.NoAnswer
        return dns_answers[record_type]

    monkeypatch.setattr(dns_checker.resolver, "resolve", resolve)

    protocol_checker = ProtocolChecker()

    async def ssl_info(hostname, port):
        return {
            "ssl_version": "TLSv1.3",
            "certificate": {"subject": {"CN": hostname}},
            "cipher_suite": "TLS_AES_256_GCM_SHA384",
            "ssl_valid": True,
            "ssl_errors": [],
        }

    monkeypatch.setattr(protocol_checker, "_check_ssl", ssl_info)

    checkers = [
        AvailabilityChecker(),
        dns_checker,
        protocol_checker,
        PaywallChecker(),
        SecurityChecker(),
        HostingChecker(),
        APIChecker(),
        AdvertisingChecker(),
        BotProtectionChecker(),
        MCPChecker(),
        PerformanceChecker(),
        SEOChecker(),
        TechStackChecker(),
        PrivacyChecker(),
        AuthChecker(),
        DatabaseChecker(),
        CORSChecker(),
        MobileChecker(),
        PaymentChecker(),
        RedirectChecker(),
        GeolocationChecker(),
    ]

    async def exercise():
        results = []
        for checker in checkers:
            target = (
                "http://example.test/redirect"
                if isinstance(checker, RedirectChecker)
                else "https://example.test/"
            )
            results.append(await checker.check(target))
        results.append(await dns_checker.check_dnssec("example.test"))
        results.append(await dns_checker.reverse_dns_lookup("192.0.2.1"))
        results.append(
            await protocol_checker.check_security_headers(
                {"strict-transport-security": "max-age=1"}
            )
        )
        return results

    results = asyncio.run(exercise())
    assert len(results) == 24
    assert results[0]["status"] == "AVAILABLE"
    assert results[1]["ipv4"] == ["192.0.2.1"]
    assert results[1]["mx_records"] == ["10 mail.example.test."]
    assert results[2]["ssl_valid"] is True
    assert results[3]["detected"] is True
    assert results[5]["provider"] == "Amazon Web Services (AWS)"
    assert results[6]["has_api"] is True
    assert results[7]["has_ads"] is True
    assert results[8]["captcha_detected"] is True
    assert results[9]["has_mcp"] is True
    assert results[11]["has_title"] is True
    assert "WordPress" in results[12]["technologies"]
    assert results[13]["has_privacy_policy"] is True
    assert results[14]["has_auth"] is True
    assert results[15]["database_detected"] is True
    assert results[16]["security_level"] == "unsafe"
    assert results[17]["mobile_friendly"] is True
    assert results[18]["has_payment"] is True
    assert results[19]["http_to_https"] is True
    assert results[20]["is_cloud"] is True
    assert results[21]["enabled"] is True
    assert results[22] == "origin.example.test"
    assert results[23]["grade"] == "F"
