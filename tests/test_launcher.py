"""Launcher platform checks and startup helpers."""

from __future__ import annotations

import sys

from nexus import __version__
from nexus.desktop.launcher import check_platform, main, setup_logging


def test_linux_is_supported():
    ok, message = check_platform("linux")
    assert ok is True
    assert message == ""


def test_other_platforms_are_rejected():
    for platform in ("win32", "darwin", "freebsd"):
        ok, message = check_platform(platform)
        assert ok is False
        assert message == "NEXUS currently supports Linux only."


def test_version_flag_prints_version(capsys):
    assert main(["--version"]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"NEXUS {__version__}"


def test_unsupported_platform_exits_gracefully(monkeypatch, capsys):
    monkeypatch.setattr(sys, "platform", "darwin")
    assert main([]) == 1
    assert "supports Linux only" in capsys.readouterr().err


def test_logging_creates_rotating_file(paths):
    setup_logging(paths.log_file)
    assert paths.log_file.parent.is_dir()
    assert paths.log_file.exists()
