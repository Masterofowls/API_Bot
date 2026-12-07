import pytest

from utils import (
    escape_markdown,
    extract_domain,
    format_list,
    format_protocol_info,
    format_size,
    get_status_emoji,
    get_supported_domains,
    get_supported_protocols,
    is_valid_url,
    normalize_url,
    sanitize_filename,
    truncate_text,
    validate_user_input,
)


def test_normalize_url_adds_https():
    assert normalize_url("example.com") == "https://example.com"


def test_is_valid_url_accepts_https_domain():
    assert is_valid_url("https://example.com")


def test_truncate_text():
    assert truncate_text("abcdefgh", 6) == "abc..."


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://example.com/path", True),
        ("example.com", True),
        ("localhost:8080", True),
        ("", False),
        ("http://bad host", False),
    ],
)
def test_is_valid_url_cases(url, expected):
    assert is_valid_url(url) is expected


def test_normalize_url_preserves_scheme_and_removes_trailing_slash():
    assert normalize_url(" https://example.com/path/ ") == "https://example.com/path"
    assert normalize_url("ftp://example.com/") == "ftp://example.com"


@pytest.mark.parametrize(
    "url, expected",
    [("https://example.com/path", "example.com"), ("example.com/a", "example.com")],
)
def test_extract_domain(url, expected):
    assert extract_domain(url) == expected


def test_extract_domain_returns_none_for_malformed_url():
    assert extract_domain("http://[") is None


@pytest.mark.parametrize(
    "size, expected",
    [(0, "0.00 B"), (1024, "1.00 KB"), (1024**5, "1.00 PB")],
)
def test_format_size(size, expected):
    assert format_size(size) == expected


def test_escape_markdown_escapes_special_characters():
    assert escape_markdown("a_b.c!") == r"a\_b\.c\!"


def test_format_list_empty_limited_and_complete():
    assert format_list([]) == "None"
    assert format_list(["a", "b"], max_items=1) == "• a\n• ... and 1 more"
    assert format_list(["a", "b"], bullet="-") == "- a\n- b"


@pytest.mark.parametrize(
    "status, expected",
    [("available", "🟢"), ("SECURE", "✅"), ("unknown", "❓")],
)
def test_get_status_emoji(status, expected):
    assert get_status_emoji(status) == expected


def test_validate_user_input():
    assert validate_user_input("example.com") == (True, "")
    assert validate_user_input(" ") == (False, "Input cannot be empty")
    assert validate_user_input("x" * 2049) == (
        False,
        "URL too long (max 2048 characters)",
    )
    assert validate_user_input("anything", input_type="other") == (True, "")


def test_supported_protocol_and_domain_metadata():
    assert "web" in get_supported_protocols()
    assert "special" in get_supported_domains()
    assert format_protocol_info("https").startswith("HTTPS - Web protocols")
    assert format_protocol_info("gopher") == "GOPHER - Unknown protocol"


def test_sanitize_filename_removes_invalid_chars_and_bounds_length():
    assert sanitize_filename("  ..a/b?.txt. ") == "a_b_.txt"
    assert len(sanitize_filename("a" * 300)) == 255
