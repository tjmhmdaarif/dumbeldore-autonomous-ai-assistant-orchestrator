"""Tests for the Day 5 infrastructure helpers (scripts/infra.py)."""

from __future__ import annotations

import importlib.util
import os
import signal
import socket
import subprocess
import sys
import time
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


def test_restore_full_stashes_displaced_files(tmp_path: Path) -> None:
    root = tmp_path
    (root / "data").mkdir()
    (root / "logs").mkdir()
    (root / "data" / "new.txt").write_text("new", encoding="utf-8")
    (root / "logs" / "service.log").write_text("log", encoding="utf-8")

    archive = infra.create_backup([root / "data", root / "logs"], tmp_path / "backups", root=root)

    # files newer than the backup must not be silently kept by a full restore
    (root / "data" / "extra.txt").write_text("extra", encoding="utf-8")
    (root / "logs" / "newer.log").write_text("newer", encoding="utf-8")

    restored, displaced = infra.restore_full(archive, root, tmp_path / "stash")
    assert (restored, displaced) == (2, 2)
    assert (root / "data" / "new.txt").read_text(encoding="utf-8") == "new"
    assert not (root / "data" / "extra.txt").exists()
    assert not (root / "logs" / "newer.log").exists()

    stash = sorted((tmp_path / "stash").glob("pre-restore-*.zip"))
    assert len(stash) == 1
    with zipfile.ZipFile(stash[0]) as zf:
        assert set(zf.namelist()) == {"data/extra.txt", "logs/newer.log"}


def test_restore_full_without_displaced_files(tmp_path: Path) -> None:
    root = tmp_path
    (root / "data").mkdir()
    (root / "data" / "a.txt").write_text("a", encoding="utf-8")

    archive = infra.create_backup([root / "data"], tmp_path / "backups", root=root)
    restored, displaced = infra.restore_full(archive, root, tmp_path / "stash")

    assert (restored, displaced) == (1, 0)
    assert not list((tmp_path / "stash").glob("pre-restore-*.zip"))


def test_stop_sends_sigterm_on_posix(tmp_path: Path, monkeypatch) -> None:
    if os.name == "nt":
        pytest.skip("POSIX signal semantics only")

    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    pid_file = tmp_path / "infra-core.pid"
    monkeypatch.setattr(infra, "PID_FILE", pid_file)
    pid_file.write_text(str(proc.pid), encoding="utf-8")

    started = time.monotonic()
    code = infra.stop(timeout=5)
    elapsed = time.monotonic() - started

    assert code == 0
    assert proc.poll() is not None
    assert proc.returncode == -signal.SIGTERM
    assert elapsed < 5
    assert not pid_file.exists()
