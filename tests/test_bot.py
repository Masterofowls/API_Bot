import asyncio
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from telegram.error import BadRequest

import bot as bot_module
import config
from bot import APIBot
from bot_ui import BotUI


class FakeMessage:
    def __init__(self, text="", fail_edit=False):
        self.text = text
        self.fail_edit = fail_edit
        self.replies = []
        self.edits = []
        self.documents = []
        self.deleted = False

    async def reply_text(self, text, **kwargs):
        reply = FakeMessage(text)
        self.replies.append((text, kwargs, reply))
        return reply

    async def edit_text(self, text, **kwargs):
        if self.fail_edit:
            raise RuntimeError("message cannot be edited")
        self.edits.append((text, kwargs))

    async def edit_reply_markup(self, **kwargs):
        self.edits.append((kwargs, {}))

    async def reply_document(self, **kwargs):
        self.documents.append(kwargs)

    async def delete(self):
        self.deleted = True


class FakeAggregator:
    def __init__(self):
        self.error = None
        self.results = {"summary": {"status": "AVAILABLE"}, "data": "ok"}

    async def scan_url(self, url):
        if self.error:
            raise self.error
        return self.results

    def format_detailed_report(self, results):
        return "detailed report"

    def format_as_table(self, results):
        return "summary table"


@pytest.fixture
def bot_instance(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(bot_module, "setup_logging", lambda *args: None)
    bot = object.__new__(APIBot)
    bot.aggregator = FakeAggregator()
    bot.db = SimpleNamespace(initialize=AsyncMock(), close=AsyncMock())
    bot.active_scans = {}
    bot.start_time = None
    bot.is_running = False
    bot.last_status_update = None
    bot.update_task = None
    bot.batch_scanner = SimpleNamespace(scan_batch=AsyncMock(return_value=[]))
    bot.deep_scanner = SimpleNamespace(deep_scan=AsyncMock(return_value={}))
    bot.scan_queue = None
    bot.visual = BotUI()
    bot.cancel_flags = {}
    bot.user_data_dir = tmp_path
    return bot


def make_update(text="", user_id=7):
    message = FakeMessage(text)
    user = SimpleNamespace(id=user_id)
    update = SimpleNamespace(
        effective_user=user,
        message=message,
        effective_message=message,
    )
    return update, message


def make_context(user_data=None, bot_data=None, bot=None):
    return SimpleNamespace(
        user_data=user_data if user_data is not None else {},
        bot_data=bot_data if bot_data is not None else {},
        bot=bot,
    )


def make_query(data="", message=None, answer_error=None):
    query = SimpleNamespace(
        data=data,
        message=message if message is not None else FakeMessage(),
        answers=[],
        answer_error=answer_error,
    )

    async def answer(*args, **kwargs):
        query.answers.append((args, kwargs))
        if query.answer_error:
            raise query.answer_error

    query.answer = answer
    return query


def test_start_command_initializes_user_once_and_refreshes_last_seen(
    bot_instance, run_async
):
    update, message = make_update("/start")
    context = make_context(bot_data={"total_users": 2})

    run_async(bot_instance.start_command(update, context))
    first_seen = context.user_data["first_seen"]
    run_async(bot_instance.start_command(update, context))

    assert context.bot_data["total_users"] == 3
    assert context.user_data["first_seen"] == first_seen
    assert "preferences" in context.user_data
    assert len(message.replies) == 2
    assert "Initializing" in message.replies[0][0]


def test_start_and_status_commands_show_running_state(bot_instance, run_async):
    class TelegramBot:
        async def set_my_name(self, **kwargs):
            return None

        async def set_my_short_description(self, **kwargs):
            return None

        async def set_my_description(self, **kwargs):
            return None

    update, message = make_update("/status")
    context = make_context(
        {"scan_history": [{"url": "https://example.test"}], "bookmarks": [{}]},
        bot=TelegramBot(),
    )
    bot_instance.start_time = datetime.now() - timedelta(minutes=2)
    bot_instance.is_running = True

    run_async(bot_instance.status_command(update, context))
    text = message.replies[0][0]
    assert "Bot Status: Active" in text
    assert "Total Scans: 1" in text


def test_status_command_handles_unknown_bot_state(bot_instance, run_async):
    update, message = make_update("/status")
    context = make_context(bot=SimpleNamespace())
    run_async(bot_instance.status_command(update, context))
    assert "Bot Status: Unknown" in message.replies[0][0]


@pytest.mark.parametrize(
    ("text", "method"),
    [
        ("📚 Bookmarks", "bookmarks_command"),
        ("📊 Stats", "stats_command"),
        ("📦 Batch Scan", "batch_scan_command"),
        ("🔬 Deep Scan", "deep_scan_command"),
        ("📤 Export", "export_command"),
        ("🔴 Status", "status_command"),
        ("❓ Help", "help_command"),
    ],
)
def test_keyboard_buttons_dispatch(bot_instance, run_async, monkeypatch, text, method):
    handler = AsyncMock()
    monkeypatch.setattr(bot_instance, method, handler)
    update, _ = make_update(text)
    run_async(bot_instance.handle_keyboard_button(update, make_context()))
    handler.assert_awaited_once()


def test_bookmarks_command_limits_buttons_and_handles_empty_list(
    bot_instance, run_async
):
    empty_update, empty_message = make_update()
    run_async(bot_instance.bookmarks_command(empty_update, make_context()))
    assert config.MESSAGES["no_bookmarks"] in empty_message.replies[0][0]

    bookmarks = [
        {"url": f"https://site.test/{index}", "title": f"Site {index}"}
        for index in range(25)
    ]
    update, message = make_update()
    run_async(
        bot_instance.bookmarks_command(update, make_context({"bookmarks": bookmarks}))
    )
    markup = message.replies[0][1]["reply_markup"]
    assert len(markup.inline_keyboard) == 21
    assert "(25)" in message.replies[0][0]


def test_stats_settings_and_clear_data_prompts(bot_instance, run_async):
    update, message = make_update()
    user_data = {
        "bookmarks": [{}],
        "scan_history": [
            {"url": "https://popular.test"},
            {"url": "https://popular.test"},
            {"url": "https://other.test"},
        ],
    }
    context = make_context(user_data)
    run_async(bot_instance.stats_command(update, context))
    assert "Most Scanned" in message.replies[0][0]

    run_async(bot_instance.settings_command(update, context))
    assert len(message.replies[1][1]["reply_markup"].inline_keyboard) == 3
    run_async(bot_instance.cleardata_command(update, context))
    assert "cannot be undone" in message.replies[2][0]


def test_help_batch_deep_and_export_commands(bot_instance, run_async):
    update, message = make_update()
    context = make_context()
    run_async(bot_instance.help_command(update, context))
    assert "/deepscan" in message.replies[0][0]

    run_async(bot_instance.batch_scan_command(update, context))
    assert context.user_data["expecting_batch_urls"] is True
    run_async(bot_instance.deep_scan_command(update, context))
    assert context.user_data["expecting_deep_scan_url"] is True

    run_async(bot_instance.export_command(update, context))
    assert "No scan results" in message.replies[3][0]
    context.user_data["last_scan_result"] = {"summary": {}}
    run_async(bot_instance.export_command(update, context))
    assert len(message.replies[4][1]["reply_markup"].inline_keyboard) == 3


def test_cancel_clears_modes_and_active_scan(bot_instance, run_async):
    bot_instance.active_scans[7] = True
    update, message = make_update()
    context = make_context(
        {"expecting_batch_urls": True, "expecting_deep_scan_url": True}
    )
    run_async(bot_instance.cancel_command(update, context))
    assert context.user_data == {}
    assert 7 not in bot_instance.active_scans
    assert bot_instance.cancel_flags[7] is True
    assert "cancelled" in message.replies[0][0].lower()


def test_handle_url_routes_menu_batch_and_deep_modes(
    bot_instance, run_async, monkeypatch
):
    menu = AsyncMock()
    batch = AsyncMock()
    deep = AsyncMock()
    monkeypatch.setattr(bot_instance, "handle_keyboard_button", menu)
    monkeypatch.setattr(bot_instance, "process_batch_scan", batch)
    monkeypatch.setattr(bot_instance, "process_deep_scan", deep)
    monkeypatch.setattr(bot_module, "is_valid_url", lambda url: True)

    update, _ = make_update("📊 Stats")
    context = make_context()
    run_async(bot_instance.handle_url(update, context))
    menu.assert_awaited_once()

    update, message = make_update("https://a.test\nhttps://b.test")
    context = make_context({"expecting_batch_urls": True})
    run_async(bot_instance.handle_url(update, context))
    batch.assert_awaited_once()
    assert "expecting_batch_urls" not in context.user_data

    update, _ = make_update("https://deep.test")
    context = make_context({"expecting_deep_scan_url": True})
    run_async(bot_instance.handle_url(update, context))
    deep.assert_awaited_once()
    assert "expecting_deep_scan_url" not in context.user_data


def test_handle_url_rejects_empty_oversize_and_invalid_scan_modes(
    bot_instance, run_async, monkeypatch
):
    monkeypatch.setattr(bot_module, "is_valid_url", lambda url: url.startswith("https"))
    update, message = make_update("nonsense")
    context = make_context({"expecting_batch_urls": True})
    run_async(bot_instance.handle_url(update, context))
    assert "No valid URLs" in message.replies[0][0]

    update, message = make_update("\n".join(f"https://{i}.test" for i in range(11)))
    context = make_context({"expecting_batch_urls": True})
    run_async(bot_instance.handle_url(update, context))
    assert "Maximum is 10" in message.replies[0][0]

    update, message = make_update("not a url")
    context = make_context({"expecting_deep_scan_url": True})
    run_async(bot_instance.handle_url(update, context))
    assert "Invalid URL" in message.replies[0][0]
    assert context.user_data["expecting_deep_scan_url"] is True


def patch_url_validation(monkeypatch, *, rate=(True, ""), secure=(True, "")):
    import security_utils

    monkeypatch.setattr(security_utils, "check_rate_limit", lambda user: rate)
    monkeypatch.setattr(security_utils, "validate_url", lambda url: secure)
    monkeypatch.setattr(security_utils, "sanitize_url", lambda url: url)
    monkeypatch.setattr(bot_module, "is_valid_url", lambda url: True)
    monkeypatch.setattr(bot_module, "normalize_url", lambda url: f"normalized:{url}")


def test_handle_url_reports_validation_and_active_scan_errors(
    bot_instance, run_async, monkeypatch
):
    update, message = make_update("https://example.test")
    context = make_context()
    patch_url_validation(monkeypatch, rate=(False, "Too many requests"))
    run_async(bot_instance.handle_url(update, context))
    assert "Too many requests" in message.replies[0][0]

    patch_url_validation(monkeypatch, secure=(False, "Blocked URL"))
    run_async(bot_instance.handle_url(update, context))
    assert "Blocked URL" in message.replies[1][0]

    patch_url_validation(monkeypatch)
    bot_instance.active_scans[7] = True
    run_async(bot_instance.handle_url(update, context))
    assert "current scan" in message.replies[2][0]


def test_handle_url_success_records_scan_and_updates_bookmark(
    bot_instance, run_async, monkeypatch
):
    patch_url_validation(monkeypatch)

    async def animation(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(bot_instance.visual, "animate_scanning", animation)
    update, message = make_update("https://example.test")
    context = make_context(
        {
            "preferences": {"show_detailed": False},
            "bookmarks": [{"url": "normalized:https://example.test"}],
        }
    )
    run_async(bot_instance.handle_url(update, context))

    assert (
        context.user_data["scan_history"][0]["url"] == "normalized:https://example.test"
    )
    assert context.user_data["last_scan_result"] == bot_instance.aggregator.results
    assert context.user_data["bookmarks"][0]["last_status"] == "AVAILABLE"
    assert len(message.replies) == 3
    assert "summary table" in message.replies[1][0]
    assert bot_instance.active_scans == {}


def test_handle_url_supports_pre_cancel_timeout_and_failure(
    bot_instance, run_async, monkeypatch
):
    patch_url_validation(monkeypatch)
    update, message = make_update("https://example.test")
    context = make_context()
    bot_instance.cancel_flags[7] = True
    run_async(bot_instance.handle_url(update, context))
    assert "cancelled" in message.replies[0][2].edits[-1][0].lower()
    assert 7 not in bot_instance.active_scans

    async def timeout(awaitable, timeout):
        awaitable.close()
        raise asyncio.TimeoutError

    monkeypatch.setattr(bot_module.asyncio, "wait_for", timeout)
    run_async(bot_instance.handle_url(update, context))
    assert "timeout" in message.replies[1][2].edits[-1][0].lower()


def test_handle_url_cleans_up_after_scanner_exception(
    bot_instance, run_async, monkeypatch
):
    patch_url_validation(monkeypatch)
    bot_instance.aggregator.error = RuntimeError("scanner failed")
    update, message = make_update("https://example.test")

    async def animation(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(bot_instance.visual, "animate_scanning", animation)
    run_async(bot_instance.handle_url(update, make_context()))
    assert "scanner failed" in message.replies[0][2].edits[-1][0]
    assert bot_instance.active_scans == {}


def test_callback_dispatch_and_expired_query(bot_instance, run_async, monkeypatch):
    methods = {
        "_rescan_url": "scan:https://a.test",
        "_add_bookmark": "bookmark:https://a.test",
        "_remove_bookmark": "unbookmark:https://a.test",
        "_show_logs": "logs:https://a.test",
        "_toggle_setting": "toggle:show_detailed",
        "_refresh_bookmarks": "refresh_bookmarks",
        "_export_results": "export_json",
    }
    for method, data in methods.items():
        handler = AsyncMock()
        monkeypatch.setattr(bot_instance, method, handler)
        query = make_query(data)
        update = SimpleNamespace(
            callback_query=query, effective_user=SimpleNamespace(id=7)
        )
        run_async(bot_instance.handle_callback(update, make_context()))
        handler.assert_awaited_once()

    expired = make_query(
        "scan:https://a.test", answer_error=BadRequest("Query is too old")
    )
    update = SimpleNamespace(
        callback_query=expired, effective_user=SimpleNamespace(id=7)
    )
    run_async(bot_instance.handle_callback(update, make_context()))
    assert expired.message.edits == []


def test_callback_clear_and_cancel_data(bot_instance, run_async):
    for data in ("confirm_cleardata", "cancel_cleardata"):
        query = make_query(data)
        update = SimpleNamespace(
            callback_query=query, effective_user=SimpleNamespace(id=7)
        )
        context = make_context({"bookmarks": ["x"], "other": 1})
        run_async(bot_instance.handle_callback(update, context))
        assert query.message.edits
        if data == "confirm_cleardata":
            assert context.user_data["bookmarks"] == []
            assert context.user_data["initialized"] is True
        else:
            assert context.user_data["other"] == 1


def test_rescan_add_remove_bookmark_and_history(bot_instance, run_async):
    query = make_query(message=FakeMessage())
    context = make_context({"scan_history": [], "bookmarks": []})
    run_async(bot_instance._rescan_url(query, 7, "https://example.test", context))
    assert context.user_data["scan_history"][0]["url"] == "https://example.test"
    assert "detailed report" in query.message.edits[-1][0]

    run_async(bot_instance._add_bookmark(query, 7, "https://example.test", context))
    assert len(context.user_data["bookmarks"]) == 1
    run_async(bot_instance._add_bookmark(query, 7, "https://example.test", context))
    assert query.answers[-1][0][0] == "ℹ️ Already bookmarked!"
    run_async(bot_instance._remove_bookmark(query, 7, "https://example.test", context))
    assert context.user_data["bookmarks"] == []


def test_logs_and_setting_callbacks_cover_empty_and_populated_history(
    bot_instance, run_async
):
    query = make_query(message=FakeMessage())
    context = make_context({"scan_history": []})
    run_async(bot_instance._show_logs(query, 7, "https://example.test", context))
    assert query.answers[-1][0][0] == "No scan history found"

    context.user_data["scan_history"] = [
        {
            "url": "https://example.test",
            "results": {"summary": {"status": "AVAILABLE"}},
            "timestamp": "now",
        }
    ]
    run_async(bot_instance._show_logs(query, 7, "https://example.test", context))
    assert "AVAILABLE" in query.message.replies[0][0]

    run_async(bot_instance._toggle_setting(query, 7, "auto_bookmark", context))
    assert context.user_data["preferences"]["auto_bookmark"] is True


@pytest.mark.parametrize("export_format", ["json", "csv", "markdown", "html", "text"])
def test_exports_send_documents(bot_instance, run_async, export_format):
    query = make_query(message=FakeMessage())
    context = make_context({"last_scan_result": {"url": "https://example.test"}})
    run_async(bot_instance._export_results(query, 7, export_format, context))
    assert query.message.documents
    assert query.message.documents[0]["filename"].startswith("scan_result.")
    assert query.message.deleted is True


def test_export_handles_missing_invalid_and_conversion_error(
    bot_instance, run_async, monkeypatch
):
    query = make_query(message=FakeMessage())
    run_async(bot_instance._export_results(query, 7, "json", make_context()))
    assert "No scan results" in query.message.edits[-1][0]

    context = make_context({"last_scan_result": {"url": "https://example.test"}})
    run_async(bot_instance._export_results(query, 7, "unknown", context))
    assert "Unknown format" in query.message.edits[-1][0]

    monkeypatch.setattr(bot_module.ExportHandler, "to_json", lambda result: 1 / 0)
    run_async(bot_instance._export_results(query, 7, "json", context))
    assert "Export failed" in query.message.edits[-1][0]


def test_refresh_bookmarks_updates_and_handles_empty_and_scanner_errors(
    bot_instance, run_async
):
    query = make_query(message=FakeMessage())
    run_async(bot_instance._refresh_bookmarks(query, 7, make_context()))
    assert query.answers[-1][0][0] == "No bookmarks to refresh"

    context = make_context(
        {"bookmarks": [{"url": "https://example.test"}, {"url": "https://bad.test"}]}
    )

    async def scan(url):
        if "bad" in url:
            raise RuntimeError("offline")
        return {"summary": {"status": "AVAILABLE"}}

    bot_instance.aggregator.scan_url = scan
    run_async(bot_instance._refresh_bookmarks(query, 7, context))
    assert context.user_data["bookmarks"][0]["last_status"] == "AVAILABLE"
    assert "refreshed" in query.message.replies[0][0]


def test_batch_and_deep_scan_save_success_results(bot_instance, run_async):
    update, message = make_update()
    context = make_context()
    batch_results = [{"url": "https://example.test", "status": "AVAILABLE"}]

    async def scan_batch(urls, callback, cancel_check):
        await callback(1, 1, urls[0])
        assert cancel_check() is False
        return batch_results

    bot_instance.batch_scanner.scan_batch = scan_batch
    run_async(
        bot_instance.process_batch_scan(update, ["https://example.test"], context)
    )
    assert context.user_data["last_scan_result"]["results"] == batch_results

    deep_result = {"base_url": "https://example.test", "pages_scanned": 1}

    async def deep_scan(url, callback, cancel_check):
        await callback(1, 1, url)
        assert cancel_check() is False
        return deep_result

    bot_instance.deep_scanner.deep_scan = deep_scan
    run_async(bot_instance.process_deep_scan(update, "https://example.test", context))
    assert context.user_data["last_scan_result"] == {
        "type": "deep_scan",
        "result": deep_result,
    }
    assert len(message.replies[0][2].edits) == 2


def test_batch_and_deep_scan_handle_timeout_cancel_and_edit_failure(
    bot_instance, run_async, monkeypatch
):
    update, message = make_update()
    context = make_context()

    async def timeout(awaitable, timeout):
        awaitable.close()
        raise asyncio.TimeoutError

    monkeypatch.setattr(bot_module.asyncio, "wait_for", timeout)
    bot_instance.cancel_flags[7] = True
    run_async(bot_instance.process_batch_scan(update, ["https://a.test"], context))
    assert 7 not in bot_instance.cancel_flags
    run_async(bot_instance.process_deep_scan(update, "https://a.test", context))
    assert 7 not in bot_instance.cancel_flags
    assert "timeout" in message.replies[0][2].edits[-1][0].lower()
    assert "timeout" in message.replies[1][2].edits[-1][0].lower()


def test_webapp_data_single_batch_deep_and_invalid_payloads(
    bot_instance, run_async, monkeypatch
):
    async def animation(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(bot_instance.visual, "animate_scanning", animation)
    update, message = make_update()
    update.effective_message.web_app_data = SimpleNamespace(
        data=json.dumps({"mode": "single", "urls": ["https://example.test"]})
    )
    context = make_context()
    run_async(bot_instance.handle_webapp_data(update, context))
    assert context.user_data["last_scan_result"] == bot_instance.aggregator.results
    assert bot_instance.active_scans == {}

    batch = AsyncMock()
    deep = AsyncMock()
    monkeypatch.setattr(bot_instance, "process_batch_scan", batch)
    monkeypatch.setattr(bot_instance, "process_deep_scan", deep)
    update.effective_message.web_app_data.data = json.dumps(
        {"mode": "batch", "urls": ["https://a.test"]}
    )
    run_async(bot_instance.handle_webapp_data(update, context))
    batch.assert_awaited_once()

    update.effective_message.web_app_data.data = json.dumps(
        {"mode": "deep", "urls": ["https://a.test"]}
    )
    run_async(bot_instance.handle_webapp_data(update, context))
    deep.assert_awaited_once()

    update.effective_message.web_app_data.data = "{"
    run_async(bot_instance.handle_webapp_data(update, context))
    assert "Error processing WebApp data" in message.replies[-1][0]


def test_webapp_data_handles_missing_urls_active_scans_and_single_timeout(
    bot_instance, run_async, monkeypatch
):
    update, message = make_update()
    update.effective_message.web_app_data = SimpleNamespace(
        data=json.dumps({"mode": "single", "urls": []})
    )
    run_async(bot_instance.handle_webapp_data(update, make_context()))
    assert "No URLs provided" in message.replies[0][0]

    update.effective_message.web_app_data.data = json.dumps(
        {"mode": "single", "urls": ["https://example.test"]}
    )
    bot_instance.active_scans[7] = True
    run_async(bot_instance.handle_webapp_data(update, make_context()))
    assert "current scan" in message.replies[2][0]
    bot_instance.active_scans.clear()

    async def timeout(awaitable, timeout):
        awaitable.close()
        raise asyncio.TimeoutError

    monkeypatch.setattr(bot_module.asyncio, "wait_for", timeout)
    run_async(bot_instance.handle_webapp_data(update, make_context()))
    assert "timeout" in message.replies[-1][2].edits[-1][0].lower()


def test_status_updater_rate_limit_error_and_offline(bot_instance, run_async):
    class TelegramBot:
        def __init__(self, fail=False):
            self.names = []
            self.descriptions = []
            self.fail = fail

        async def set_my_name(self, **kwargs):
            self.names.append(kwargs)
            if self.fail:
                raise RuntimeError("name failure")

        async def set_my_short_description(self, **kwargs):
            self.descriptions.append(kwargs)

        async def set_my_description(self, **kwargs):
            self.descriptions.append(kwargs)

    telegram_bot = TelegramBot()
    run_async(bot_instance._update_bot_status(telegram_bot))
    assert telegram_bot.names[-1]["name"].startswith("🔴")

    bot_instance.is_running = True
    bot_instance.start_time = datetime.now() - timedelta(days=1, hours=2)
    run_async(bot_instance._update_bot_status(telegram_bot, force=True))
    assert telegram_bot.descriptions[-2]["short_description"].startswith("🟢 Active")

    last_update = bot_instance.last_status_update
    run_async(bot_instance._update_bot_status(telegram_bot))
    assert bot_instance.last_status_update == last_update
    run_async(bot_instance._update_bot_status(TelegramBot(fail=True), force=True))


def test_lifecycle_and_background_tasks(bot_instance, run_async, monkeypatch):
    import performance

    monkeypatch.setattr(bot_module, "start_log_server", AsyncMock())
    monkeypatch.setattr(performance, "warm_up", AsyncMock())

    class DummyTask:
        def __init__(self):
            self.cancelled = False

        def done(self):
            return False

        def cancel(self):
            self.cancelled = True

        def __await__(self):
            async def finished():
                return None

            return finished().__await__()

    created = []

    def create_task(coroutine):
        coroutine.close()
        task = DummyTask()
        created.append(task)
        return task

    monkeypatch.setattr(bot_module.asyncio, "create_task", create_task)

    class TelegramBot:
        async def set_my_name(self, **kwargs):
            return None

        async def set_my_short_description(self, **kwargs):
            return None

        async def set_my_description(self, **kwargs):
            return None

    application = SimpleNamespace(bot_data={}, bot=TelegramBot())
    run_async(bot_instance.post_init(application))
    assert bot_instance.is_running is True
    assert application.bot_data["total_users"] == 0
    assert bot_instance.update_task is created[-1]

    monkeypatch.setattr(bot_module.asyncio, "sleep", AsyncMock())
    run_async(bot_instance.post_shutdown(application))
    assert bot_instance.is_running is False
    assert bot_instance.db.close.await_count == 1
    assert bot_instance.update_task.cancelled is True


def test_idle_periodic_tasks_exit_without_waiting(bot_instance, run_async):
    bot_instance.is_running = False
    run_async(bot_instance._periodic_cache_cleanup())
    run_async(bot_instance._periodic_status_update(SimpleNamespace()))


def test_run_without_token_returns_without_building_application(
    bot_instance, monkeypatch
):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", None)
    bot_instance.run()
    assert not hasattr(bot_instance, "application")


def test_constructor_initializes_components_and_user_data_dir(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(bot_module, "setup_logging", lambda *args: None)
    for name in (
        "ResultAggregator",
        "Database",
        "BatchScanner",
        "DeepScanner",
        "ScanQueue",
        "BotUI",
    ):
        monkeypatch.setattr(bot_module, name, lambda *args, **kwargs: SimpleNamespace())

    bot = APIBot()

    assert bot.active_scans == {}
    assert bot.cancel_flags == {}
    assert bot.user_data_dir.is_dir()


def test_run_registers_handlers_without_starting_external_services(
    bot_instance, monkeypatch
):
    class ApplicationStub:
        def __init__(self):
            self.handlers = []
            self.polling_updates = None

        def add_handler(self, handler):
            self.handlers.append(handler)

        def run_polling(self, **kwargs):
            self.polling_updates = kwargs["allowed_updates"]

    class BuilderStub:
        def token(self, value):
            assert value == "test-token"
            return self

        def persistence(self, value):
            return self

        def post_init(self, callback):
            return self

        def post_shutdown(self, callback):
            return self

        def job_queue(self, value):
            return self

        def build(self):
            return app

    app = ApplicationStub()
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(
        bot_module.Application, "builder", staticmethod(lambda: BuilderStub())
    )
    monkeypatch.setattr(
        bot_module.asyncio,
        "get_event_loop",
        lambda: (_ for _ in ()).throw(RuntimeError()),
    )
    loop = SimpleNamespace()
    monkeypatch.setattr(bot_module.asyncio, "new_event_loop", lambda: loop)
    monkeypatch.setattr(bot_module.asyncio, "set_event_loop", lambda value: None)

    bot_instance.run()

    assert bot_instance.application is app
    assert len(app.handlers) == 15
    assert app.polling_updates is not None


def test_main_constructs_and_runs_bot(monkeypatch):
    bot = SimpleNamespace(run=AsyncMock())
    bot.run = lambda: setattr(bot, "ran", True)
    monkeypatch.setattr(bot_module, "APIBot", lambda: bot)

    bot_module.main()

    assert bot.ran is True


def test_callback_error_is_reported_to_user(bot_instance, run_async, monkeypatch):
    monkeypatch.setattr(
        bot_instance, "_add_bookmark", AsyncMock(side_effect=RuntimeError("failed"))
    )
    query = make_query("bookmark:https://example.test")
    update = SimpleNamespace(callback_query=query, effective_user=SimpleNamespace(id=7))

    run_async(bot_instance.handle_callback(update, make_context()))

    assert "failed" in query.message.replies[0][0]


def test_bookmark_keyboard_edit_failure_is_ignored(bot_instance, run_async):
    query = make_query(message=FakeMessage(fail_edit=True))
    context = make_context({"bookmarks": []})

    run_async(bot_instance._add_bookmark(query, 7, "https://example.test", context))

    assert len(context.user_data["bookmarks"]) == 1


def test_rescan_error_and_bounded_history(bot_instance, run_async):
    bot_instance.aggregator.error = RuntimeError("offline")
    query = make_query(message=FakeMessage())
    context = make_context({"scan_history": []})

    run_async(bot_instance._rescan_url(query, 7, "https://broken.test", context))
    assert "offline" in query.message.edits[-1][0]

    bot_instance.aggregator.error = None
    context.user_data["preferences"] = {"show_detailed": False}
    context.user_data["scan_history"] = [
        {"url": f"https://site.test/{index}"} for index in range(100)
    ]
    run_async(bot_instance._rescan_url(query, 7, "https://site.test", context))
    assert len(context.user_data["scan_history"]) == 100
    assert context.user_data["scan_history"][-1]["url"] == "https://site.test"
    assert "summary table" in query.message.edits[-1][0]


def test_batch_and_deep_results_fallback_when_progress_message_cannot_be_edited(
    bot_instance, run_async
):
    update, _ = make_update()
    context = make_context()
    original_reply = update.message.reply_text

    async def reply_with_uneditable_first(text, **kwargs):
        reply = await original_reply(text, **kwargs)
        if text.startswith(bot_instance.visual.EMOJIS["loading"][0]):
            reply.fail_edit = True
        return reply

    update.message.reply_text = reply_with_uneditable_first
    bot_instance.batch_scanner.scan_batch = AsyncMock(
        return_value=[{"status": "success"}]
    )
    run_async(bot_instance.process_batch_scan(update, ["https://a.test"], context))
    assert "results" in context.user_data["last_scan_result"]
    assert len(update.message.replies) == 2

    bot_instance.deep_scanner.deep_scan = AsyncMock(return_value={"pages_scanned": 1})
    run_async(bot_instance.process_deep_scan(update, "https://a.test", context))
    assert context.user_data["last_scan_result"]["type"] == "deep_scan"
    assert len(update.message.replies) == 4


def test_batch_and_deep_cancel_after_completed_scan(bot_instance, run_async):
    update, message = make_update()
    context = make_context()
    bot_instance.cancel_flags[7] = True
    bot_instance.batch_scanner.scan_batch = AsyncMock(return_value=[])
    run_async(bot_instance.process_batch_scan(update, ["https://a.test"], context))
    assert 7 not in bot_instance.cancel_flags
    assert "cancelled" in message.replies[0][2].edits[-1][0].lower()

    bot_instance.cancel_flags[7] = True
    bot_instance.deep_scanner.deep_scan = AsyncMock(return_value={})
    run_async(bot_instance.process_deep_scan(update, "https://a.test", context))
    assert 7 not in bot_instance.cancel_flags
    assert "cancelled" in message.replies[1][2].edits[-1][0].lower()


def test_handle_url_legacy_rejection_and_scan_history_limit(
    bot_instance, run_async, monkeypatch
):
    import security_utils

    monkeypatch.setattr(security_utils, "check_rate_limit", lambda user: (True, ""))
    monkeypatch.setattr(security_utils, "validate_url", lambda url: (True, ""))
    monkeypatch.setattr(security_utils, "sanitize_url", lambda url: url)
    monkeypatch.setattr(bot_module, "is_valid_url", lambda url: False)
    update, message = make_update("https://example.test")
    run_async(bot_instance.handle_url(update, make_context()))
    assert config.MESSAGES["invalid_url"] in message.replies[0][0]

    monkeypatch.setattr(bot_module, "is_valid_url", lambda url: True)
    monkeypatch.setattr(bot_module, "normalize_url", lambda url: url)

    async def animation(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(bot_instance.visual, "animate_scanning", animation)
    history = [{"url": f"https://old.test/{index}"} for index in range(100)]
    context = make_context({"scan_history": history})
    run_async(bot_instance.handle_url(update, context))
    assert len(context.user_data["scan_history"]) == 100
    assert context.user_data["scan_history"][-1]["url"] == "https://example.test"


def test_webapp_unknown_mode_is_acknowledged_and_active_single_scan_is_rejected(
    bot_instance, run_async
):
    update, message = make_update()
    update.effective_message.web_app_data = SimpleNamespace(
        data=json.dumps({"mode": "unknown", "urls": ["https://example.test"]})
    )
    run_async(bot_instance.handle_webapp_data(update, make_context()))
    assert len(message.replies) == 1

    bot_instance.active_scans[7] = True
    update.effective_message.web_app_data.data = json.dumps(
        {"mode": "single", "urls": ["https://example.test"]}
    )
    run_async(bot_instance.handle_webapp_data(update, make_context()))
    assert "current scan" in message.replies[-1][0]


def test_periodic_status_task_handles_cancellation(
    bot_instance, run_async, monkeypatch
):
    bot_instance.is_running = True
    monkeypatch.setattr(
        bot_module.asyncio,
        "sleep",
        AsyncMock(side_effect=asyncio.CancelledError),
    )

    run_async(bot_instance._periodic_status_update(SimpleNamespace()))
