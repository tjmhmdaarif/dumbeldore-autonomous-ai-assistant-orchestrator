#!/usr/bin/env python3
"""Day 2 runtime integration check for the Hermes personal AI OS.

Verifies the Hermes runtime surface and executes one authorized, self-contained
test task. The only writes are inside the git-ignored ``tmp/`` directory.

Usage:
    python scripts/day2_runtime_check.py

Exit code 0 only when every critical check passes.
"""

from __future__ import annotations

import hashlib
import json
import os
import queue
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE = Path(r"C:\Users\muham\AppData\Local\hermes\profiles\dumbeldore")
CONFIG = PROFILE / "config.yaml"
TASKBOT_PY = (
    Path(r"C:\Users\muham\AppData\Local\hermes\installs\4a1fe4b05fca0404")
    / "environments"
    / "4c254ffae42346c9b75bfd44950ec831"
    / "venv"
    / "Scripts"
    / "python.exe"
)
TASKBOT_SERVER = (
    PROFILE / "skills" / "dumbeldore" / "scripts" / "taskbot" / "server.py"
)
SCRATCH = ROOT / "tmp" / "day2-runtime-check"
RESULT_JSON = SCRATCH / "result.json"

EXPECTED_TASKBOT_TOOLS = {
    "taskbot_create_task",
    "taskbot_get_task",
    "taskbot_list_tasks",
    "taskbot_set_status",
    "taskbot_spawn",
    "taskbot_report",
    "taskbot_status",
}

results: list[dict[str, str]] = []


def check(name: str, ok: bool, detail: str, critical: bool = True) -> None:
    results.append(
        {
            "check": name,
            "status": "PASS" if ok else ("WARN" if critical is False else "FAIL"),
            "detail": detail,
            "critical": critical,
        }
    )


def run(cmd: list[str], timeout: int = 60, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=str(cwd or ROOT),
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )


def first_line(text: str, limit: int = 300) -> str:
    text = (text or "").strip()
    return (text.splitlines()[0] if text else "")[:limit]


def tracked_tree_clean() -> bool:
    """True when no tracked file is modified or staged."""
    staged = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=ROOT,
        capture_output=True,
    ).returncode
    unstaged = subprocess.run(
        ["git", "diff", "--quiet"],
        cwd=ROOT,
        capture_output=True,
    ).returncode
    return staged == 0 and unstaged == 0


def probe_taskbot() -> tuple[bool, list[str], str]:
    """Start the taskbot MCP server over stdio and exercise its public surface."""
    if not TASKBOT_PY.exists():
        return False, [], f"MCP interpreter not found: {TASKBOT_PY}"
    if not TASKBOT_SERVER.exists():
        return False, [], f"MCP server not found: {TASKBOT_SERVER}"

    proc = subprocess.Popen(
        [str(TASKBOT_PY), str(TASKBOT_SERVER)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    lines: queue.Queue[str] = queue.Queue()

    def reader() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.put(line)

    threading.Thread(target=reader, daemon=True).start()

    def send(obj: dict) -> None:
        assert proc.stdin is not None
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def recv(timeout: float = 60.0) -> dict:
        try:
            raw = lines.get(timeout=timeout)
        except queue.Empty as exc:
            raise TimeoutError("MCP server did not answer") from exc
        return json.loads(raw)

    try:
        send(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "day2-runtime-check", "version": "1.0"},
                },
            }
        )
        initialized = recv()
        if "error" in initialized:
            return False, [], f"initialize failed: {initialized['error']}"

        send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        listed = recv()
        tools = (listed.get("result") or {}).get("tools", [])
        names = sorted(t.get("name", "") for t in tools)
        if names != sorted(EXPECTED_TASKBOT_TOOLS):
            return False, names, f"unexpected tool set: {names}"

        send(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "taskbot_status", "arguments": {}},
            }
        )
        status = recv()
        status_text = ""
        if not status.get("error"):
            status_text = "".join(
                c.get("text", "")
                for c in (status.get("result") or {}).get("content", [])
            )
        else:
            return False, names, f"taskbot_status failed: {status['error']}"

        return True, names, status_text or "(no output)"
    except Exception as exc:  # noqa: BLE001 - report any MCP failure verbatim
        return False, [], f"{type(exc).__name__}: {exc}"
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def main() -> int:
    started = datetime.now(timezone.utc)
    SCRATCH.mkdir(parents=True, exist_ok=True)

    print("Day 2 runtime integration check")
    print(f"started: {started.isoformat(timespec='seconds')}")
    print(f"repo:    {ROOT}")

    # --- repository ---------------------------------------------------------
    repo = run(["git", "rev-parse", "--is-inside-work-tree"])
    branch = run(["git", "branch", "--show-current"]).stdout.strip()
    head = run(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    check(
        "repo",
        repo.stdout.strip() == "true",
        f"branch={branch or '?'} head={head or '?'}",
    )

    user_name = run(["git", "config", "user.name"]).stdout.strip()
    user_email = run(["git", "config", "user.email"]).stdout.strip()
    check(
        "git_identity",
        bool(user_name and user_email),
        f"{user_name!r} <{user_email}>",
    )

    # --- Python / Hermes -----------------------------------------------------
    check(
        "python",
        sys.version_info[:2] >= (3, 13),
        f"{sys.version.split()[0]} at {sys.executable}",
    )

    hermes = run(["hermes", "--version"], timeout=60)
    check(
        "hermes_version",
        hermes.returncode == 0 and "Hermes Agent" in hermes.stdout,
        first_line(hermes.stdout or hermes.stderr),
    )

    # --- Day 1 audit ---------------------------------------------------------
    audit = run([sys.executable, "scripts/env_audit.py"], timeout=120)
    audit_out = (audit.stdout or "") + (audit.stderr or "")
    check(
        "env_audit",
        audit.returncode == 0
        and "Hermes Personal AI OS" in audit_out
        and "Done." in audit_out,
        f"exit={audit.returncode}, {len(audit_out)} chars",
    )

    # --- profile / tools / MCP ----------------------------------------------
    cfg = CONFIG.read_text(encoding="utf-8", errors="replace") if CONFIG.exists() else ""
    required_cfg = [
        "default: stepfun/step-3.7-flash:free",
        "provider: nous",
        "dumbeldore-taskbot",
        "terminal",
        "delegation",
        "computer_use",
        "file",
    ]
    missing = [item for item in required_cfg if item not in cfg]
    check(
        "profile_config",
        bool(cfg) and not missing,
        "expected model/provider/toolset entries present"
        if not missing
        else f"missing: {missing}",
    )

    mcp_cmd_match = re.search(
        r'dumbeldore-taskbot:\s*\n\s*command:\s*"([^"]+)"', cfg
    )
    check(
        "taskbot_command",
        bool(mcp_cmd_match) and Path(mcp_cmd_match.group(1)).exists(),
        mcp_cmd_match.group(1) if mcp_cmd_match else "no command found in config",
    )

    ok, tool_names, status_text = probe_taskbot()
    check(
        "taskbot_mcp",
        ok,
        f"{len(tool_names)} tools; status: {first_line(status_text, 120)}",
    )

    # --- authorized smoke task ----------------------------------------------
    smoke = SCRATCH / "smoke"
    smoke_exists = smoke.exists()
    before_clean = tracked_tree_clean()
    smoke_detail = ""
    try:
        smoke.mkdir(parents=True, exist_ok=True)
        values = [3, 1, 4, 1, 5, 9, 2, 6]
        (smoke / "input.json").write_text(
            json.dumps({"values": values}), encoding="utf-8"
        )
        (smoke / "compute.py").write_text(
            "import json, pathlib\n"
            "base = pathlib.Path(__file__).resolve().parent\n"
            "data = json.loads((base / 'input.json').read_text())\n"
            "values = data['values']\n"
            "out = {\n"
            "    'count': len(values),\n"
            "    'sum': sum(values),\n"
            "    'sum_squares': sum(v * v for v in values),\n"
            "}\n"
            "(base / 'output.json').write_text(json.dumps(out, sort_keys=True), encoding='utf-8')\n"
            "print(json.dumps(out, sort_keys=True))\n",
            encoding="utf-8",
        )
        proc = run([sys.executable, "compute.py"], cwd=smoke, timeout=30)
        output = json.loads((smoke / "output.json").read_text(encoding="utf-8"))
        expected = {"count": 8, "sum": 31, "sum_squares": 173}
        digest = hashlib.sha256((smoke / "output.json").read_bytes()).hexdigest()
        stable = json.loads((smoke / "output.json").read_text(encoding="utf-8")) == output
        smoke_detail = (
            f"exit={proc.returncode}, output={output}, sha256={digest[:16]}..., "
            f"stable={stable}"
        )
        check(
            "smoke_task",
            proc.returncode == 0 and output == expected and stable,
            smoke_detail,
        )
    except Exception as exc:  # noqa: BLE001
        check("smoke_task", False, f"{type(exc).__name__}: {exc}")
    finally:
        shutil.rmtree(smoke, ignore_errors=True)

    after_clean = tracked_tree_clean()
    scope_ok = before_clean == after_clean
    check(
        "scope_guard",
        scope_ok,
        f"tracked_tree_clean_before={before_clean}, after={after_clean}, unchanged={scope_ok}",
    )

    # --- secrets / ignored state --------------------------------------------
    tracked = run(["git", "ls-files"]).stdout.splitlines()
    forbidden = [
        path
        for path in tracked
        if path == ".env"
        or path.endswith((".pem", ".key"))
        or path in {"credentials.json", "token.json"}
    ]
    check("secrets_not_tracked", not forbidden, f"forbidden tracked files: {forbidden or 'none'}")
    check(
        "env_gitignored",
        run(["git", "check-ignore", "-q", ".env"]).returncode == 0,
        ".env is git-ignored",
    )

    # --- task database / gateway (informational) -----------------------------
    db_path = PROFILE / "skills" / "dumbeldore" / "taskbot.db"
    db_count = "unknown"
    if db_path.exists():
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            db_count = str(con.execute("select count(*) from task").fetchone()[0])
            con.close()
        except Exception as exc:  # noqa: BLE001
            db_count = f"error: {exc}"
    check("taskbot_db", True, f"{db_count} task(s) in {db_path.name}", critical=False)

    gateway_state = {}
    gateway_file = PROFILE / "gateway_state.json"
    if gateway_file.exists():
        try:
            gateway_state = json.loads(gateway_file.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            gateway_state = {}
    pid = gateway_state.get("pid")
    alive = False
    if isinstance(pid, int):
        listed = run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], timeout=20)
        alive = str(pid) in listed.stdout
    check(
        "gateway",
        gateway_state.get("gateway_state") == "running" and alive,
        f"state={gateway_state.get('gateway_state')!r}, pid={pid}, alive={alive}, "
        f"platforms={','.join((gateway_state.get('platforms') or {}).keys()) or 'none'}",
        critical=False,
    )

    # --- report --------------------------------------------------------------
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    warned = sum(1 for r in results if r["status"] == "WARN")
    critical_failed = any(
        r["status"] == "FAIL" and r["critical"] for r in results
    )
    overall = "PASS" if not critical_failed else "FAIL"

    print()
    for item in results:
        print(f"[{item['status']:4}] {item['check']}: {item['detail']}")
    print()
    print(f"SUMMARY: {passed} passed, {failed} failed, {warned} warning(s)")
    print(f"RESULT:  {overall}")
    print(f"evidence: {RESULT_JSON.relative_to(ROOT)}")

    RESULT_JSON.write_text(
        json.dumps(
            {
                "started": started.isoformat(timespec="seconds"),
                "finished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "overall": overall,
                "summary": {"passed": passed, "failed": failed, "warnings": warned},
                "checks": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
