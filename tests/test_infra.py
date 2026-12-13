"""Tests for the Day 5 infrastructure helpers (scripts/infra.py)."""

from __future__ import annotations

import importlib.util
import os
import socket
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("infra", ROOT / "scripts" / "infra.py")
assert SPEC is not None and SPEC.loader is not None
infra = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(infra)


def test_backup_and_restore_roundtrip(tmp_path: Path) -> None:
    data = tmp_path / "data"
    logs = tmp_path / "logs"
    data.mkdir()
    logs.mkdir()
    (data / "notes.txt").write_text("hello", encoding="utf-8")
    (logs / "service.log").write_text("log line", encoding="utf-8")

    archive = infra.create_backup(
        [data, logs],
        tmp_path / "backups",
        now=infra.datetime(2026, 12, 12, 23, 0, 0),
        root=tmp_path,
    )
    assert archive.exists()
    assert archive.name == "core-backup-20261212T230000Z.zip"

    (data / "notes.txt").unlink()
    (logs / "service.log").unlink()

    restored = infra.restore_backup(archive, tmp_path)
    assert restored == 2
    assert (data / "notes.txt").read_text(encoding="utf-8") == "hello"
    assert (logs / "service.log").read_text(encoding="utf-8") == "log line"


def test_restore_rejects_paths_outside_root(tmp_path: Path) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../evil.txt", "bad")

    with pytest.raises(RuntimeError):
        infra.restore_backup(archive, tmp_path / "root")


def test_restore_missing_archive_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        infra.restore_backup(tmp_path / "nope.zip", tmp_path)


def test_backup_with_nothing_to_back_up_raises(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        infra.create_backup([tmp_path / "missing"], tmp_path / "backups", root=tmp_path)


def test_pid_alive_handles_none_and_self() -> None:
    assert infra.pid_alive(None) is False
    assert infra.pid_alive(os.getpid()) is True


def test_probe_fails_on_closed_port() -> None:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    result = infra.probe(port=port, timeout=0.5)
    assert result["ok"] is False
    assert result["status"] is None
