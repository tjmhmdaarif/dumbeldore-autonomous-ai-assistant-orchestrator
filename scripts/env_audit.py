#!/usr/bin/env python3
"""Reproducible environment audit for the Hermes personal AI OS mission.

Read-only. Prints versions, disk, GPU, service availability, and which
environment-variable NAMES are set. Never prints secret values.

Usage:
    python scripts/env_audit.py
"""

from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], timeout: int = 60) -> str:
    """Run a command, return a single-line summary (never secrets)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or p.stderr).strip()
        return out.splitlines()[0][:220] if out else "not found"
    except FileNotFoundError:
        return "not found"
    except Exception as exc:  # noqa: BLE001 - diagnostic tool
        return f"error: {exc}"


def section(title: str) -> None:
    print(f"\n== {title} ==")


def tool(cmd: list[str]) -> str:
    return run(cmd)


def disk_row(path: str | os.PathLike) -> str:
    try:
        usage = shutil.disk_usage(path)
        return f"{path}: {usage.total / 1024**3:.1f} GiB total, {usage.free / 1024**3:.1f} GiB free"
    except Exception as exc:  # noqa: BLE001
        return f"{path}: unavailable ({exc})"


def port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def find_vaults(home: Path, max_depth: int = 4) -> list[str]:
    """Bounded search for .obsidian folders (avoid walking node_modules etc.)."""
    skip = {"node_modules", ".git", "AppData", "Library", "Documents\\GitHub"}
    found: list[str] = []

    def walk(path: Path, depth: int) -> None:
        if len(found) >= 5 or depth > max_depth:
            return
        try:
            for child in path.iterdir():
                if child.name in skip or child.name.startswith(".git"):
                    continue
                if (child / ".obsidian").is_dir():
                    found.append(str(child))
                if child.is_dir() and depth < max_depth:
                    walk(child, depth + 1)
        except (OSError, PermissionError):
            return

    for root in [home, home / "Documents", home / "OneDrive", home / "Projects"]:
        if root.exists():
            walk(root, 1)
    return found


def main() -> int:
    print("Hermes Personal AI OS — environment audit")
    print(f"time: {__import__('datetime').datetime.now().isoformat(timespec='seconds')}")

    section("System")
    print(f"platform: {platform.platform()} ({platform.machine()})")
    print(f"python: {sys.version.split()[0]} at {sys.executable}")
    print(f"user/home: {os.environ.get('USERNAME', '?')} / {Path.home()}")

    section("Tooling")
    for name, cmd in [
        ("git", ["git", "--version"]),
        ("rustc", ["rustc", "--version"]),
        ("cargo", ["cargo", "--version"]),
        ("node", ["node", "--version"]),
        ("npm", ["npm", "--version"]),
        ("docker", ["docker", "--version"]),
        ("n8n", ["n8n", "--version"]),
        ("code", ["code", "--version"]),
        ("hermes", ["hermes", "--version"]),
        ("gh", ["gh", "--version"]),
    ]:
        print(f"{name:8}: {tool(cmd if name not in {'npm', 'code'} else ["cmd", "/c", " ".join(cmd)])}")

    section("Disk")
    print(disk_row("C:/"))
    print(disk_row("E:/"))
    if not Path("E:/").exists():
        print("E:/ not present on this machine")

    section("GPU")
    print(tool(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]))

    section("Services")
    print(f"n8n :5678: {'open' if port_open('127.0.0.1', 5678) else 'closed'}")
    print(f"docker ps: {tool(['docker', 'ps', '--format', '{{.Names}} {{.Image}}'])}")

    section("Obsidian")
    home = Path.home()
    candidates = [
        home / "Obsidian",
        home / "Documents" / "Obsidian",
        home / "OneDrive" / "Obsidian",
        Path(r"C:\Users\muham\Obsidian"),
    ]
    found = [str(p) for p in candidates if p.is_dir()]
    print("candidate folders:", found or "none")
    print("vaults with .obsidian:", find_vaults(home) or "none found")

    section("GitHub")
    gh_status = run(["gh", "auth", "status"], timeout=20)
    print("auth:", gh_status.splitlines()[0] if gh_status else "not found")
    print(f"git user: {run(['git', 'config', '--global', 'user.name'])} <{run(['git', 'config', '--global', 'user.email'])}>")

    section("Environment variable NAMES (values hidden)")
    env_files = [
        Path(os.environ.get("HERMES_HOME", r"C:\Users\muham\AppData\Local\hermes")) / ".env",
        Path(r"C:\Users\muham\AppData\Local\hermes\profiles\dumbeldore\.env"),
    ]
    names: set[str] = set()
    for path in env_files:
        try:
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    names.add(line.split("=", 1)[0].strip())
        except FileNotFoundError:
            continue
    interesting = sorted(n for n in names if any(k in n.upper() for k in ("N8N", "GITHUB", "GOOGLE", "GMAIL", "TELEGRAM", "DISCORD", "PROVIDER", "MODEL")))
    print("relevant names:", ", ".join(interesting) or "none matched")
    print(f"total variable names in Hermes env files: {len(names)}")

    print("\nDone. This is a snapshot, not a guarantee for later days.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())