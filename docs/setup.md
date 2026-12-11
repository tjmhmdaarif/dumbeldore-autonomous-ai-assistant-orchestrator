# Setup Guide — Day 1

Reproducible setup for the mission. Nothing here requires paid services.
Commands are Windows PowerShell unless noted.

## 1. Prerequisites (verified present)

- Windows 11, Python 3.13+ (Hermes runtime 3.14.9), Node 22+ (26.13 installed),
  Rust/Cargo 1.89+, Git 2.56+, VS Code 1.149+, GitHub CLI 2.102.
- GitHub CLI authenticated: `gh auth status` → `tjmhmdaarif`, scopes include
  `repo`.

If a tool is missing on another machine: install it, re-run the audit, and update
`docs/environment-audit.md` rather than assuming.

## 2. Repository setup

```powershell
cd C:\Users\muham\Projects\hermes-personal-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

The Python core service (Day 3) will add its own dependencies to
`requirements.txt`/`pyproject.toml`. Do not install project packages before then
unless a module requires them.

## 3. Environment audit

```powershell
python scripts/env_audit.py
```

It prints versions, disk space, GPU, Docker/n8n/Obsidian availability, GitHub
auth, and which environment variable **names** are set. It never prints values.

## 4. Credentials (safe handling)

- Secrets belong in Hermes' environment/secret store or the OS secret store —
  never in this repo, Obsidian, or chat logs.
- `.env.example` documents variable names only. Copy to `.env` locally if a
  script needs it, and keep `.env` git-ignored.
- For new integrations, prefer OAuth/authorized flows. If a bot token or API key
  is required, add it through the existing secret mechanism; do not paste it
  into this chat or commit it.
- GitHub pushes use the existing `gh` authentication; no token in the repo.

## 5. Optional/local services (later days)

- **Docker / Compose:** not installed today. Decide between Docker Desktop and a
  native install (Day 5). Keep images on E: if C: fills up.
- **n8n:** not installed. Docker or `npm i -g n8n` (Day 10). Do not start it
  until the install method is chosen and the port (5678) is free.
- **Obsidian:** no vault yet. Create it when Day 6 arrives; prefer E: if C:
  headroom is tight. Existing notes, if any, must be preserved — no migrations
  without a backup.
- **Gmail/Google:** not configured. Day 14 needs an authorized account and a
  supported OAuth/app-password flow; set it up through the official flow, not by
  sharing passwords.

## 6. Running the AI assistant

The assistant for this mission runs from the `dumbeldore` Hermes profile:

- Select the `dumbeldore` profile in the Hermes desktop sidebar, or run with
  `hermes --profile dumbeldore`.
- It has the orchestration skill and the taskbot MCP (task tracking, spawning,
  reporting). Use the taskbot workflow: create → plan → run → report.
- Voice: wake word "dumbeldore", local STT, Edge TTS — configured but not yet
  mic-tested; test before relying on hands-free use.

## 7. Verifying a setup

A setup is only "working" when:

1. `python scripts/env_audit.py` runs clean and matches expectations.
2. The agent can complete a trivial authorized task and the result is recorded.
3. Any service you claim is running responds to a real check (port/health/API),
   not just "started".
4. Logs show no secret values.

Record results in `docs/module-tracker.md` and the daily note.

## 8. Core service (Day 3)

The core service lives in `services/core/` and uses a project venv (Python
3.13.18, created with uv). The system Python is 3.13.5 and the Hermes runtime
is 3.14.9; do not use the pip-less Hermes runtime for the service.

```powershell
uv venv .venv --python 3.13
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn services.core.main:app --reload
.venv\Scripts\python.exe -m pytest -q
```

Environment variables (all optional; `CORE_` prefix):

| Variable | Default | Purpose |
| --- | --- | --- |
| `CORE_APP_NAME` | `dumbeldore-core` | Service name |
| `CORE_ENVIRONMENT` | `development` | `development`, `staging`, or `production` |
| `CORE_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `CORE_HOST` | `127.0.0.1` | Bind address (localhost-only by default) |
| `CORE_PORT` | `8000` | Bind port (1–65535) |
| `CORE_VERSION` | `0.3.0` | API/service version |
| `CORE_DOCS_ENABLED` | `true` | Enable `/docs` and `/openapi.json` |

Run: `.venv\Scripts\python.exe -m uvicorn services.core.main:app --reload`.
Health: `http://127.0.0.1:8000/health`; docs: `/docs`. `/redoc` is not
mounted (404 by design). To run with production settings:

```powershell
$env:CORE_ENVIRONMENT="production"
.venv\Scripts\python.exe -m uvicorn services.core.main:app --port 8010
```

The `.env` file is git-ignored; `.env.example` lists the names. The service
keeps no database/auth/secrets yet; those are later modules. Do not expose it
on the LAN or enable docs in production without a decision.

## 9. Rust component (Day 4)

The Rust component lives in `rust/note-search/` and uses the installed Rust
1.89 toolchain. `target/` is git-ignored; `Cargo.lock` is committed.

```powershell
cargo build --release --manifest-path rust/note-search/Cargo.toml
cargo test --manifest-path rust/note-search/Cargo.toml
cargo fmt --check --manifest-path rust/note-search/Cargo.toml
.venv\Scripts\python.exe scripts/benchmark_note_search.py
```

Run the binary directly with
`rust\note-search\target\release\note-search.exe` (or `cargo run --release
--manifest-path rust/note-search/Cargo.toml`). The component is a library +
JSON CLI; it is not yet wired into the Python core. The benchmark writes under
`tmp/` (git-ignored).