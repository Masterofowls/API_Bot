import builtins
import sys
from types import SimpleNamespace

import test_setup


def test_python_version_check(capsys):
    assert test_setup.check_python_version() is True
    assert "Checking Python version" in capsys.readouterr().out


def test_python_version_check_rejects_old_versions(monkeypatch, capsys):
    monkeypatch.setattr(
        test_setup.sys,
        "version_info",
        SimpleNamespace(major=3, minor=8, micro=0),
    )
    assert test_setup.check_python_version() is False
    assert "requires 3.9+" in capsys.readouterr().out


def test_check_dependencies_reports_missing_import(monkeypatch, capsys):
    original_import = builtins.__import__

    def import_with_missing(name, *args, **kwargs):
        if name == "telegram":
            raise ImportError("missing")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_with_missing)
    assert test_setup.check_dependencies() is False
    assert "telegram (missing)" in capsys.readouterr().out


def test_check_env_file_handles_missing_invalid_and_configured_files(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    assert test_setup.check_env_file() is False

    (tmp_path / ".env").write_text("TELEGRAM_BOT_TOKEN=your_bot_token_here\n")
    assert test_setup.check_env_file() is False
    (tmp_path / ".env").write_text("TELEGRAM_BOT_TOKEN=synthetic-test-token\n")
    assert test_setup.check_env_file() is True
    assert "Bot token configured" in capsys.readouterr().out


def test_database_scanner_and_bot_import_checks():
    assert test_setup.check_database() is True
    assert test_setup.test_scanners() is True
    assert test_setup.test_bot_import() is True


def test_main_reports_success_and_failure(monkeypatch, capsys):
    monkeypatch.setattr(
        test_setup,
        "check_python_version",
        lambda: True,
    )
    monkeypatch.setattr(test_setup, "check_dependencies", lambda: True)
    monkeypatch.setattr(test_setup, "check_env_file", lambda: True)
    monkeypatch.setattr(test_setup, "check_database", lambda: True)
    monkeypatch.setattr(test_setup, "test_scanners", lambda: True)
    monkeypatch.setattr(test_setup, "test_bot_import", lambda: True)
    test_setup.main()
    assert "All checks passed" in capsys.readouterr().out

    monkeypatch.setattr(test_setup, "check_env_file", lambda: False)
    test_setup.main()
    assert "Some checks failed" in capsys.readouterr().out


def test_dependency_check_success():
    assert sys.version_info.major >= 3
    assert test_setup.check_dependencies() is True
