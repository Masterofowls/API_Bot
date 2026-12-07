import pytest

from security_utils import (
    DataEncryption,
    InputValidator,
    RateLimitTracker,
    SecurityHeaders,
    check_rate_limit,
    sanitize_text,
    sanitize_url,
    validate_url,
)


@pytest.mark.parametrize(
    "url, valid",
    [
        ("https://example.com", True),
        ("example.com", True),
        ("", False),
        ("javascript:alert(1)", False),
        ("https://example.com/" + "x" * 2050, False),
        ("file:///etc/passwd", False),
        ("https:///missing-host", False),
    ],
)
def test_validate_url(url, valid):
    assert InputValidator.validate_url(url)[0] is valid


def test_sanitize_url_preserves_safe_parts_and_adds_scheme():
    assert InputValidator.sanitize_url(" example.com/a?q=1#fragment ") == (
        "https://example.com/a?q=1"
    )
    assert sanitize_url("https://example.com") == "https://example.com"


@pytest.mark.parametrize(
    "name, expected",
    [("My site", True), ("", False), ("x" * 101, False), ("<script>", False)],
)
def test_validate_bookmark_name(name, expected):
    assert InputValidator.validate_bookmark_name(name)[0] is expected


def test_sanitize_text_removes_script_and_event_handler_patterns():
    assert (
        InputValidator.sanitize_text(
            "  <script>alert(1)</script>javascript:ok onload=bad  "
        )
        == "ok bad"
    )
    assert InputValidator.sanitize_text("") == ""
    assert sanitize_text("safe") == "safe"


def test_rate_limit_tracker_enforces_window(monkeypatch):
    tracker = RateLimitTracker()
    timestamps = iter([100.0, 101.0, 102.0, 161.0])
    monkeypatch.setattr("time.time", lambda: next(timestamps))

    assert tracker.check_rate_limit(7, max_requests=2, time_window=60) == (True, None)
    assert tracker.check_rate_limit(7, max_requests=2, time_window=60) == (True, None)
    allowed, message = tracker.check_rate_limit(7, max_requests=2, time_window=60)
    assert allowed is False
    assert message == "Rate limit exceeded. Try again in 58s"
    assert tracker.check_rate_limit(7, max_requests=2, time_window=60) == (True, None)


def test_security_headers_and_data_redaction():
    headers = SecurityHeaders.get_security_headers()
    assert headers["X-Frame-Options"] == "DENY"
    assert DataEncryption.hash_sensitive_data("token") == (
        DataEncryption.hash_sensitive_data("token")
    )
    redacted = DataEncryption.redact_sensitive_info(
        "api_key=abc password: secret user@example.com"
    )
    assert "abc" not in redacted
    assert "secret" not in redacted
    assert "***EMAIL***" in redacted


def test_convenience_validate_url():
    assert validate_url("example.com") == (True, None)


def test_convenience_rate_limit_uses_shared_tracker(monkeypatch):
    class AllowedTracker:
        def check_rate_limit(self, user_id):
            return user_id == 12, None

    monkeypatch.setattr("security_utils.rate_limit_tracker", AllowedTracker())
    assert check_rate_limit(12) == (True, None)
    assert check_rate_limit(13) == (False, None)
