from database import Database


async def setup_database(path):
    db = Database(str(path))
    await db.initialize()
    return db


def test_database_user_workflows(tmp_path, run_async):
    db = run_async(setup_database(tmp_path / "bot.db"))

    assert run_async(db.register_user(1, "alice", "Alice", "A"))
    assert run_async(db.register_user(1, "alice2", "Alice", "B"))
    assert run_async(db.get_total_users()) == 1
    assert run_async(db.get_user_preferences(1)) == {
        "show_detailed": True,
        "auto_bookmark": False,
        "notification_enabled": True,
    }
    assert run_async(
        db.update_user_preferences(1, {"show_detailed": False, "auto_bookmark": True})
    )
    assert run_async(db.get_user_preferences(1))["auto_bookmark"] == 1

    assert run_async(db.add_bookmark(1, "https://example.com", "Example"))
    assert run_async(db.add_bookmark(1, "https://example.com"))
    assert run_async(db.is_bookmarked(1, "https://example.com"))
    bookmarks = run_async(db.get_bookmarks(1))
    assert len(bookmarks) == 1
    assert bookmarks[0]["title"] == "Example"
    assert run_async(db.update_bookmark_status(1, "https://example.com", "AVAILABLE"))

    scan = {"status": "AVAILABLE", "count": 1}
    assert run_async(db.save_scan_history(1, "https://example.com", scan))
    assert run_async(db.save_scan_history(1, "https://example.com", {"status": "UP"}))
    assert run_async(db.save_scan_history(1, "https://example.net", {"status": "DOWN"}))
    site_history = run_async(db.get_scan_history(1, "https://example.com"))
    assert scan in [entry["scan_data"] for entry in site_history]
    assert len(run_async(db.get_scan_history(1))) == 3
    assert run_async(db.get_stats(1)) == {
        "total_bookmarks": 1,
        "total_scans": 3,
        "most_scanned_url": "https://example.com",
        "most_scanned_count": 2,
    }
    assert run_async(db.get_user_stats(1))["bookmarks_count"] == 1
    assert run_async(db.remove_bookmark(1, "https://example.com"))
    assert not run_async(db.is_bookmarked(1, "https://example.com"))
    run_async(db.close())


def test_database_defaults_for_unknown_user(tmp_path, run_async):
    db = run_async(setup_database(tmp_path / "empty.db"))
    assert run_async(db.get_bookmarks(99)) == []
    assert run_async(db.get_user_preferences(99))["show_detailed"] is True
    assert run_async(db.get_stats(99)) == {
        "total_bookmarks": 0,
        "total_scans": 0,
        "most_scanned_url": None,
        "most_scanned_count": 0,
    }
    assert run_async(db.get_total_users()) == 0


def test_database_reports_storage_errors(tmp_path, run_async):
    db = Database(str(tmp_path / "missing" / "bot.db"))
    assert run_async(db.add_bookmark(1, "https://example.com")) is False
    assert run_async(db.remove_bookmark(1, "https://example.com")) is False
    assert run_async(db.get_bookmarks(1)) == []
    assert run_async(db.is_bookmarked(1, "https://example.com")) is False
    assert run_async(db.update_bookmark_status(1, "https://example.com", "UP")) is False
    assert run_async(db.save_scan_history(1, "https://example.com", {})) is False
    assert run_async(db.get_scan_history(1)) == []
    assert run_async(db.get_user_preferences(1)) == {}
    assert run_async(db.update_user_preferences(1, {})) is False
    assert run_async(db.get_stats(1)) == {}
    assert run_async(db.register_user(1)) is False
    assert run_async(db.get_total_users()) == 0
