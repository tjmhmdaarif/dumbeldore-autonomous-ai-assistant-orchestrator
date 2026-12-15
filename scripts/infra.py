#!/usr/bin/env python3
"""Local infrastructure runner for the Dumbeldore core service (Day 5).

Docker is not installed on the development machine, so this script is the tested
fallback: it runs the FastAPI service as a managed local process and provides
health checks, backups, restores, and a recovery drill.

Commands:
    up            start the service (or report it already running)
    status        show tracked process and health state
    health        probe /health; exit 0 when healthy
    restart       stop, then start
    stop          stop the tracked service
    backup        zip data/ and logs/ into backups/
    restore [ZIP] [--full]  restore a backup (default: latest); --full replaces extras after stashing them
    drill         start -> backup -> data loss -> restore -> crash -> restart
    doctor        environment report (docker, python, dirs, port)

Run with the project venv:
    .venv\\Scripts\\python.exe scripts/infra.py up
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
LOGS_DIR = ROOT / "logs"
BACKUPS_DIR = ROOT / "backups"
TMP_DIR = ROOT / "tmp"
PID_FILE = TMP_DIR / "infra-core.pid"
SERVICE_LOG = LOGS_DIR / "core-service.log"
COMPOSE_FILE = ROOT / "infrastructure" / "docker-compose.yml"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
START_TIMEOUT = 30.0


# --------------------------------------------------------------------------- #
# Environment and process helpers
# --------------------------------------------------------------------------- #

def _venv_python() -> Path | None:
    candidate = ROOT / ".venv" / "Scripts" / "python.exe"
    return candidate if candidate.exists() else None


def _ensure_venv() -> None:
    """Re-exec with the project venv when its dependencies are importable there."""
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
        return
    except ImportError:
        pass
    venv = _venv_python()
    if venv and venv.resolve() != Path(sys.executable).resolve():
        os.execv(venv, [str(venv), str(Path(__file__).resolve()), *sys.argv[1:]])
    raise SystemExit(
        "Missing dependencies. Install them with:\n"
        "  .venv\\Scripts\\python.exe -m pip install -r requirements.txt"
    )


def _host() -> str:
    return os.environ.get("CORE_HOST", DEFAULT_HOST)


def _port() -> int:
    raw = os.environ.get("CORE_PORT", str(DEFAULT_PORT))
    try:
        port = int(raw)
    except ValueError:
        raise SystemExit(f"CORE_PORT must be an integer, got {raw!r}")
    if not 1 <= port <= 65535:
        raise SystemExit(f"CORE_PORT out of range: {port}")
    return port


def probe(host: str | None = None, port: int | None = None, timeout: float = 2.0) -> dict:
    """GET /health and return a result dict (never raises)."""
    host = host or _host()
    port = port or _port()
    url = f"http://{host}:{port}/health"
    try:
        with urlopen(url, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
            ok = response.status == 200 and body.get("status") in {"ok", "ready"}
            return {"ok": ok, "url": url, "status": response.status, "body": body}
    except Exception as exc:  # noqa: BLE001 - a failed probe is a valid result
        return {"ok": False, "url": url, "status": None, "body": str(exc)}


def _read_pid() -> int | None:
    try:
        return int(PID_FILE.read_text(encoding="utf-8").strip())
    except (FileNotFoundError, ValueError):
        return None


def _write_pid(pid: int) -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(f"{pid}\n", encoding="utf-8")


def _clear_pid() -> None:
    PID_FILE.unlink(missing_ok=True)


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _kill(pid: int) -> None:
    """Force-terminate a process (no graceful shutdown)."""
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
        if not handle:
            return
        try:
            kernel32.TerminateProcess(handle, 1)
        finally:
            kernel32.CloseHandle(handle)
    else:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


# --------------------------------------------------------------------------- #
# Service lifecycle
# --------------------------------------------------------------------------- #

def start() -> int:
    pid = _read_pid()
    if pid_alive(pid):
        print(f"Already running (pid {pid}).")
        return 0
    _clear_pid()

    host, port = _host(), _port()
    if probe(host, port)["ok"]:
        print(
            f"ERROR: http://{host}:{port}/health is answering but no tracked process is running.",
            file=sys.stderr,
        )
        print("Refusing to start a duplicate. Stop the existing process or use another CORE_PORT.",
              file=sys.stderr)
        return 1

    python = _venv_python() or Path(sys.executable)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    command = [
        str(python), "-m", "uvicorn", "services.core.main:app",
        "--host", host, "--port", str(port), "--log-level", "info",
    ]
    env = os.environ.copy()
    env.update({"CORE_HOST": host, "CORE_PORT": str(port), "PYTHONUNBUFFERED": "1"})

    log_handle = open(SERVICE_LOG, "a", encoding="utf-8")
    popen_kwargs: dict = {"cwd": ROOT, "env": env, "stdout": log_handle, "stderr": subprocess.STDOUT}
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    try:
        proc = subprocess.Popen(command, **popen_kwargs)
    finally:
        log_handle.close()

    _write_pid(proc.pid)
    print(f"Starting {SERVICE_NAME} on http://{host}:{port} (pid {proc.pid}) ...")

    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            print(f"ERROR: process exited with code {proc.returncode}; see {SERVICE_LOG}", file=sys.stderr)
            _clear_pid()
            return 1
        result = probe(host, port, timeout=1.0)
        if result["ok"]:
            print(f"Healthy: {json.dumps(result['body'])}")
            return 0
        time.sleep(0.25)

    print(f"ERROR: timed out after {START_TIMEOUT}s waiting for /health", file=sys.stderr)
    print(f"See {SERVICE_LOG}", file=sys.stderr)
    return 1


def _stop_gracefully(pid: int, timeout: float) -> bool:
    """Ask the process to stop; force only if it ignores the request."""
    if os.name == "nt":
        # Windows console apps have no SIGTERM; taskkill is best-effort.
        subprocess.run(["taskkill", "/PID", str(pid)], capture_output=True, text=True)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            return True

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and pid_alive(pid):
        time.sleep(0.2)

    if pid_alive(pid):
        _kill(pid)
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and pid_alive(pid):
            time.sleep(0.1)
    return not pid_alive(pid)


def stop(timeout: float = 8.0) -> int:
    pid = _read_pid()
    if not pid_alive(pid):
        _clear_pid()
        print("Service is not running.")
        return 0
    print(f"Stopping {SERVICE_NAME} (pid {pid}) ...")
    if not _stop_gracefully(pid, timeout):
        print(f"ERROR: pid {pid} still alive after {timeout}s", file=sys.stderr)
        return 1
    _clear_pid()
    print("Stopped.")
    return 0


def restart() -> int:
    code = stop(timeout=5)
    if code != 0:
        return code
    return start()


# --------------------------------------------------------------------------- #
# Backup / restore
# --------------------------------------------------------------------------- #

def create_backup(
    sources: list[Path],
    backups_dir: Path = BACKUPS_DIR,
    now: datetime | None = None,
    root: Path = ROOT,
) -> Path:
    now = now or datetime.now(timezone.utc)
    backups_dir.mkdir(parents=True, exist_ok=True)
    target = backups_dir / f"core-backup-{now.strftime('%Y%m%dT%H%M%SZ')}.zip"

    included = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for source in sources:
            if not source.exists():
                continue
            paths = [source] if source.is_file() else sorted(source.rglob("*"))
            for path in paths:
                if not path.is_file():
                    continue
                archive.write(path, path.relative_to(root).as_posix())
                included += 1

    if included == 0:
        target.unlink(missing_ok=True)
        raise RuntimeError("nothing to back up")
    return target


def restore_backup(archive: Path, root: Path = ROOT) -> int:
    if not archive.exists():
        raise FileNotFoundError(archive)
    restored = 0
    root_resolved = root.resolve()
    with zipfile.ZipFile(archive) as zf:
        for member in zf.namelist():
            if member.endswith("/"):
                continue
            destination = (root / member).resolve()
            if destination != root_resolved and root_resolved not in destination.parents:
                raise RuntimeError(f"unsafe path in archive: {member}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(destination, "wb") as dst:
                shutil.copyfileobj(src, dst)
            restored += 1
    return restored


def restore_full(
    archive: Path,
    root: Path = ROOT,
    stash_dir: Path = BACKUPS_DIR,
) -> tuple[int, int]:
    """Restore every archived file, stashing-then-removing newer files.

    Returns (restored, displaced). Displaced files are written to a stash zip
    before removal, so a full restore is reversible.
    """
    with zipfile.ZipFile(archive) as zf:
        members = {name for name in zf.namelist() if not name.endswith("/")}

    displaced: list[str] = []
    for sub in ("data", "logs"):
        base = root / sub
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                if relative not in members:
                    displaced.append(relative)

    if displaced:
        stash_dir.mkdir(parents=True, exist_ok=True)
        stash = stash_dir / f"pre-restore-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.zip"
        with zipfile.ZipFile(stash, "w", zipfile.ZIP_DEFLATED) as zf:
            for relative in sorted(displaced):
                zf.write(root / relative, relative)
        for relative in displaced:
            (root / relative).unlink()

    restored = restore_backup(archive, root)
    return restored, len(displaced)


def _latest_backup() -> Path | None:
    if not BACKUPS_DIR.exists():
        return None
    archives = sorted(BACKUPS_DIR.glob("core-backup-*.zip"))
    return archives[-1] if archives else None


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #

SERVICE_NAME = "core"


def cmd_up(args: argparse.Namespace) -> int:
    return start()


def cmd_status(args: argparse.Namespace) -> int:
    pid = _read_pid()
    alive = pid_alive(pid)
    result = probe()
    print(f"tracked pid: {pid if pid else 'none'} ({'alive' if alive else 'not running'})")
    print(f"health: {'OK' if result['ok'] else 'FAILED'} ({result['url']})")
    if result["ok"]:
        print(f"body: {json.dumps(result['body'])}")
    if result["ok"] and not alive:
        print("note: something else is answering on this port (not tracked by this runner).")
    return 0 if result["ok"] else 1


def cmd_health(args: argparse.Namespace) -> int:
    result = probe()
    if result["ok"]:
        print(f"OK {result['url']} {json.dumps(result['body'])}")
        return 0
    print(f"FAILED {result['url']}: {result['body']}", file=sys.stderr)
    return 1


def cmd_restart(args: argparse.Namespace) -> int:
    return restart()


def cmd_stop(args: argparse.Namespace) -> int:
    return stop()


def cmd_backup(args: argparse.Namespace) -> int:
    archive = create_backup([DATA_DIR, LOGS_DIR])
    print(f"Backup: {archive.relative_to(ROOT)} ({archive.stat().st_size} bytes)")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    archive = Path(args.archive) if args.archive else _latest_backup()
    if archive is None:
        print("No backups found in backups/.", file=sys.stderr)
        return 1
    archive = archive if archive.is_absolute() else ROOT / archive
    label = archive.relative_to(ROOT) if archive.is_relative_to(ROOT) else archive
    try:
        if args.full:
            restored, displaced = restore_full(archive)
            print(f"Full restore: {restored} file(s) restored from {label}.")
            if displaced:
                print(f"{displaced} newer file(s) stashed in a pre-restore zip and removed.")
            else:
                print("No newer files to displace.")
        else:
            restored = restore_backup(archive)
            print(f"Restored {restored} file(s) from {label} (additive; use --full to replace extras).")
    except Exception as exc:  # noqa: BLE001 - surface a clean CLI error
        print(f"ERROR: restore failed: {exc}", file=sys.stderr)
        return 1
    return 0


def _report(steps: list[tuple[str, bool, str]]) -> int:
    failed = [name for name, ok, _ in steps if not ok]
    print()
    if failed:
        print(f"DRILL FAILED: {', '.join(failed)}")
        return 1
    print(f"DRILL PASSED: {len(steps)}/{len(steps)} checks")
    return 0


def cmd_drill(args: argparse.Namespace) -> int:
    steps: list[tuple[str, bool, str]] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        steps.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

    print("Drill: start -> backup -> data loss -> restore -> crash -> restart\n")

    if start() != 0:
        record("start", False, "exit code nonzero")
        return _report(steps)
    record("start", True)

    result = probe()
    record("health after start", result["ok"], json.dumps(result["body"]) if result["ok"] else str(result["body"]))

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    marker = DATA_DIR / "recovery-marker.txt"
    marker.write_text(f"drill {datetime.now(timezone.utc).isoformat()}\n", encoding="utf-8")
    record("write data marker", marker.is_file())

    archive = create_backup([DATA_DIR, LOGS_DIR])
    record("backup", True, archive.name)

    marker.unlink(missing_ok=True)
    record("simulate data loss", not marker.exists())

    restore_backup(archive)
    record("restore backup", marker.is_file() and marker.read_text(encoding="utf-8").startswith("drill "))

    pid = _read_pid()
    if pid and pid_alive(pid):
        _kill(pid)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and pid_alive(pid):
        time.sleep(0.1)
    _clear_pid()
    record("kill -9 (simulated crash)", not pid_alive(pid))

    if start() != 0:
        record("restart after crash", False, "exit code nonzero")
        return _report(steps)
    record("restart after crash", True)

    result = probe()
    record("health after restart", result["ok"])
    record("data survived restart", marker.is_file())

    stop(timeout=3)
    print("Service stopped.")
    return _report(steps)


def cmd_doctor(args: argparse.Namespace) -> int:
    docker = shutil.which("docker")
    print(f"python: {sys.version.split()[0]} ({sys.executable})")
    print(f"docker: {docker or 'not installed'}")
    print(f"docker compose: {'available' if _compose_exists() else 'not available'}")
    for label, path in (("data", DATA_DIR), ("logs", LOGS_DIR), ("backups", BACKUPS_DIR), ("tmp", TMP_DIR)):
        state = "exists" if path.exists() else "missing"
        print(f"{label + ':':8s} {path.relative_to(ROOT) if path.exists() else path} ({state})")
    print(f"port {_port()}: {'already answering' if probe()['ok'] else 'free'}")
    print(f"compose file: {'present' if COMPOSE_FILE.exists() else 'missing'} (not executed: Docker unavailable)")
    return 0


def _compose_exists() -> bool:
    for name in ("docker", "docker-compose"):
        if shutil.which(name):
            return True
    return False


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dumbeldore local infrastructure (fallback runner)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("up", help="start the core service")
    sub.add_parser("status", help="show process and health state")
    sub.add_parser("health", help="probe /health")
    sub.add_parser("restart", help="stop then start")
    sub.add_parser("stop", help="stop the core service")
    sub.add_parser("backup", help="back up data/ and logs/")

    restore_parser = sub.add_parser("restore", help="restore a backup (default: latest)")
    restore_parser.add_argument("archive", nargs="?", help="path to a zip backup")
    restore_parser.add_argument(
        "--full",
        action="store_true",
        help="replace data/ and logs/, stashing newer files in a pre-restore zip",
    )

    sub.add_parser("drill", help="run the end-to-end recovery drill")
    sub.add_parser("doctor", help="show environment details")
    return parser


def main(argv: list[str] | None = None) -> int:
    _ensure_venv()
    args = build_parser().parse_args(argv)
    commands = {
        "up": cmd_up,
        "status": cmd_status,
        "health": cmd_health,
        "restart": cmd_restart,
        "stop": cmd_stop,
        "backup": cmd_backup,
        "restore": cmd_restore,
        "drill": cmd_drill,
        "doctor": cmd_doctor,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
