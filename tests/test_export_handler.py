import json

from export_handler import ExportHandler

RESULTS = {
    "url": "https://example.com",
    "status": "AVAILABLE",
    "scanners": {
        "availability": {
            "status": "AVAILABLE",
            "nested": {"a": 1},
            "items": ["a", "b"],
        }
    },
    "summary": {"accessible": True},
}


def test_json_export_is_valid_and_supports_compact_format():
    assert json.loads(ExportHandler.to_json(RESULTS)) == RESULTS
    assert "\n" not in ExportHandler.to_json(RESULTS, pretty=False)


def test_csv_export_flattens_only_scalar_scanner_values():
    csv = ExportHandler.to_csv(RESULTS)
    assert "scanner,url,status" in csv
    assert "availability,https://example.com,AVAILABLE" in csv
    assert ExportHandler.to_csv({}) == "No data to export"


def test_markdown_and_html_exports_contain_report_data():
    markdown = ExportHandler.to_markdown(RESULTS)
    assert "## URL: https://example.com" in markdown
    assert "### availability" in markdown
    assert "- **nested:** 1 items" in markdown
    assert "## Summary" in markdown

    html = ExportHandler.to_html(RESULTS)
    assert "<!DOCTYPE html>" in html
    assert "https://example.com" in html
    assert "<td>AVAILABLE</td>" in html


def test_text_export_handles_nested_values():
    text = ExportHandler.to_text_report(RESULTS)
    assert "URL: https://example.com" in text
    assert "nested: 1 properties" in text
    assert "items: 2 items" in text


def test_shareable_link_selects_supported_and_default_formats():
    assert ExportHandler.create_shareable_link(
        RESULTS, "json"
    ) == ExportHandler.to_json(RESULTS)
    assert ExportHandler.create_shareable_link(RESULTS, "csv") == ExportHandler.to_csv(
        RESULTS
    )
    assert ExportHandler.create_shareable_link(RESULTS, "markdown") == (
        ExportHandler.to_markdown(RESULTS)
    )
    assert ExportHandler.create_shareable_link(
        RESULTS, "html"
    ) == ExportHandler.to_html(RESULTS)
    assert ExportHandler.create_shareable_link(RESULTS, "text") == (
        ExportHandler.to_text_report(RESULTS)
    )
