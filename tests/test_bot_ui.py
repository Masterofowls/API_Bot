import asyncio

from bot_ui import BotUI


def test_progress_bar_handles_empty_and_partial_progress():
    assert BotUI.create_progress_bar(0, 0, width=3) == "▱▱▱"
    assert BotUI.create_progress_bar(1, 4, width=4) == "▰▱▱▱ 25%"


def test_scan_result_includes_optional_fields_only_when_present():
    basic = BotUI.format_scan_result({})
    assert "Scan Complete" in basic
    assert "URL:" not in basic
    detailed = BotUI.format_scan_result(
        {
            "url": "https://example.com",
            "status": "success",
            "summary": {"accessible": True},
        }
    )
    assert "✅ Status: success" in detailed
    assert "• accessible: True" in detailed


def test_batch_and_deep_scan_reports_limit_displayed_urls():
    batch = BotUI.format_batch_result(
        [{"status": "success", "url": f"https://example.com/{i}"} for i in range(11)],
        1.25,
    )
    assert "✅ Successful: 11" in batch
    assert "... and 1 more" in batch

    deep = BotUI.format_deep_scan_result(
        {
            "base_url": "https://example.com",
            "pages_scanned": 9,
            "max_depth_reached": 2,
            "visited_urls": [f"https://example.com/{i}" for i in range(9)],
        }
    )
    assert "Pages Scanned: 9" in deep
    assert "... and 1 more" in deep


def test_animation_progress_and_edit_failure(monkeypatch):
    class Message:
        def __init__(self, fail_at=None):
            self.edits = []
            self.fail_at = fail_at

        async def edit_text(self, text):
            if self.fail_at == len(self.edits):
                raise RuntimeError("message expired")
            self.edits.append(text)

    async def no_wait(_seconds):
        return None

    monkeypatch.setattr("bot_ui.asyncio.sleep", no_wait)

    complete = Message()
    asyncio.run(BotUI.animate_scanning(complete, "example.test"))
    assert len(complete.edits) == 6
    assert "100%" in complete.edits[-1]

    expired = Message(fail_at=1)
    asyncio.run(BotUI.animate_scanning(expired, "example.test"))
    assert len(expired.edits) == 1
