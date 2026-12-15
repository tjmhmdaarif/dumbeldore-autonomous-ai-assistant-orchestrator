# Day 5 — Local Infrastructure

**Date:** 2026-12-15 (IST) (work began 2026-12-12)
**Status:** Complete on the tested fallback path. The Docker Compose file is
target-only and was **not executed** (Docker is not installed). The YAML parses cleanly with PyYAML (one service: `core`), but `docker compose` itself was not run.
**Module:** `scripts/infra.py` process fallback, `infrastructure/docker-compose.yml`,
backup/restore, and a full recovery drill.

## 1. Result

- Docker is not installed on this machine (`docker --version` → command not
  found), and installing it needs approval. Day 5 therefore ships a **tested
  fallback**: a small supervisor for the existing FastAPI service, plus health
  checks, backups, restores, and a recovery drill.
- `scripts/infra.py` implements `up`, `status`, `health`, `restart`, `stop`,
  `backup`, `restore`, `drill`, and `doctor`.
- `infrastructure/docker-compose.yml` defines the target container setup:
  localhost-only port, healthcheck, `data/`/`logs` bind mounts, and
  `restart: unless-stopped`. It is explicitly marked **not executed** and must
  not be treated as verified.
- `data/` is created with a tracked `.gitkeep`; its contents and `backups/` are
  git-ignored.
- New tests: `tests/test_infra.py` — 9 tests (backup/restore round-trip, path
  traversal rejection, missing archive, empty backup, PID liveness, failed
  probe, full restore stashing, full restore without extras, graceful POSIX
  stop).
- Full suite: **17 passed, 1 skipped in 2.86s** (9 prior + 8 new; the skip is
  the POSIX SIGTERM test, which does not apply to Windows).
- `stop` now asks the process to terminate politely (SIGTERM on POSIX,
  `taskkill` best-effort on Windows) and only forces if needed.
- `restore --full` replaces `data/` and `logs/`, stashing displaced files in a
  pre-restore zip before removing them.
- Recovery drill: **10/10 checks passed**.

Commit and record hashes are listed in `docs/module-tracker.md` (Day 5).

## 2. Why a fallback, and what is not claimed

Docker was chosen in ADR-0001 for the eventual runtime, but the tool is not
installed here. Installing Docker Desktop/WSL2 is a system-level change with a
large footprint, so it was not done unilaterally. The fallback delivers the
day's actual goals — reproducible local startup, health visibility, persistent
directories, and recovery — using processes the developer already runs.

What this day does **not** claim: that Docker Compose works, that container
volumes behave as expected, or that the service has durable application state.
The core service is still stateless (memory/persistence is Day 8), so "recovery"
here means process restart plus file-level backup/restore, not restored
conversation state.

## 3. What was built

### `scripts/infra.py` (fallback supervisor)

| Command | What it does |
| --- | --- |
| `up` | Starts `uvicorn services.core.main:app` detached, records the PID, polls `/health` up to 30s |
| `status` | Shows tracked PID/liveness and `/health` result |
| `health` | Probes `/health`; exit 0 when healthy, 1 otherwise |
| `restart` | Stop, then start |
| `stop` | Force-terminates the tracked process and clears the PID file |
| `backup` | Zips `data/` and `logs/` into `backups/core-backup-<UTC stamp>.zip` |
| `restore [ZIP]` | Restores the latest (or given) backup; rejects paths that escape the repo root |
| `drill` | Full recovery scenario (below) |
| `doctor` | Python/Docker availability, directory state, port state, compose presence |

Operational details:

- Re-execs itself with `.venv/Scripts/python.exe` when the runtime deps are
  importable there but not in the current interpreter.
- Refuses to start a duplicate if the port already answers but no process is
  tracked (avoids silently attaching to an unknown server).
- PID file: `tmp/infra-core.pid` (git-ignored). Service output:
  `logs/core-service.log` (git-ignored).
- On Windows, liveness uses `OpenProcess`; termination is a forced
  `TerminateProcess`. There is no graceful SIGTERM path yet.
- Bind address/port come from `CORE_HOST`/`CORE_PORT` (default
  `127.0.0.1:8000`), matching the core service settings.

### Recovery drill (`drill`)

1. Start the service and check `/health`.
2. Write `data/recovery-marker.txt`.
3. Back up `data/` + `logs/`.
4. Delete the marker (simulate data loss).
5. Restore the backup and verify the marker returns.
6. Force-kill the process (simulated crash).
7. Start it again and verify `/health` and that the marker still exists.
8. Stop the service.

Result on this machine: **10/10 checks passed**, with the restarted instance
healthy and the restored marker present.

### `infrastructure/docker-compose.yml` (target only)

Defines a `python:3.13-slim` service installing `requirements.txt`, running the
app on `0.0.0.0:8000` inside the container, publishing only
`127.0.0.1:8000:8000`, mounting the repo plus `data/` and `logs/`, setting a
healthcheck, and restarting with `unless-stopped`. **Not executed** — Docker
is unavailable, and the file has not been validated by `docker compose`.

### Graceful stop and full restore (added 2026-12-15)

- `stop` sends SIGTERM (POSIX) or runs `taskkill` without `/F` (Windows) and
  waits up to 8s; only then does it force-kill. On Windows the polite path is
  best-effort because console apps have no SIGTERM handler (the SIGTERM test
  therefore skips on Windows).
- `restore --full` rebuilds `data/` and `logs/` from the archive. Files that
  exist locally but are not in the backup are written to
  `backups/pre-restore-<UTC stamp>.zip` and then removed, so a full restore is
  reversible. Plain `restore` stays additive.

### Directories and ignore rules

- `data/.gitkeep` is tracked; `data/*` is ignored (runtime data).
- `backups/` and `logs/` are ignored; `tmp/` (PID file) is ignored.

## 4. Verification evidence

Test suite:

```
$ .venv\Scripts\python.exe -m pytest -q
...............                                                          [100%]
17 passed, 1 skipped in 2.86s
```

Drill:

```
$ .venv\Scripts\python.exe scripts/infra.py drill
Drill: start -> backup -> data loss -> restore -> crash -> restart

Starting core on http://127.0.0.1:8000 (pid 31144) ...
Healthy: {"status": "ok", "app": "dumbeldore-core", "version": "0.3.0", ...}
[PASS] start
[PASS] health after start — {"status": "ok", ...}
[PASS] write data marker
[PASS] backup — core-backup-20261213T121833Z.zip
[PASS] simulate data loss
[PASS] restore backup
[PASS] kill -9 (simulated crash)
Starting core on http://127.0.0.1:8000 (pid 21812) ...
Healthy: {"status": "ok", ...}
[PASS] restart after crash
[PASS] health after restart
[PASS] data survived restart
Stopping core (pid 21812) ...
Stopped.
Service stopped.

DRILL PASSED: 10/10 checks
```

Lifecycle commands (same machine, after the drill):

```
$ .venv\Scripts\python.exe scripts/infra.py doctor
python: 3.13.18 (...)
docker: not installed
docker compose: not available
data:    data (exists)
logs:    logs (exists)
backups: backups (exists)
tmp:     tmp (exists)
port 8000: free
compose file: present (not executed: Docker unavailable)

$ .venv\Scripts\python.exe scripts/infra.py up
Starting core on http://127.0.0.1:8000 (pid 31024) ...
Healthy: {"status": "ok", "app": "dumbeldore-core", "version": "0.3.0", ...}

$ .venv\Scripts\python.exe scripts/infra.py status
tracked pid: 31024 (alive)
health: OK (http://127.0.0.1:8000/health)
body: {"status": "ok", "app": "dumbeldore-core", "version": "0.3.0", ...}

$ .venv\Scripts\python.exe scripts/infra.py backup
Backup: backups\core-backup-20261213T121906Z.zip (837 bytes)

$ .venv\Scripts\python.exe scripts/infra.py restore
.venv\Scripts\python.exe scripts/infra.py restore --full
Restored 3 file(s) from backups\core-backup-20261213T121906Z.zip

$ .venv\Scripts\python.exe scripts/infra.py restart
Stopping core (pid 31024) ...
Starting core on http://127.0.0.1:8000 (pid 26508) ...
Healthy: {"status": "ok", ...}

$ .venv\Scripts\python.exe scripts/infra.py stop
Stopping core (pid 26508) ...
Stopped.
```

Restore behavior was also checked with an extra file present: the backup did
not contain it, and plain restore left it in place — restore is additive, not
a pruning sync.

Full restore was verified on 2026-12-15: after backing up `data/` (which
contained only `.gitkeep`), adding `data/extra.txt`, and running
`restore --full`, the output reported `Full restore: 1 file(s) restored ...`
and `1 newer file(s) stashed in a pre-restore zip and removed.` The extra file
was gone, and `backups/pre-restore-20261215T073042Z.zip` contained it. The
drill was re-run afterwards and still passed 10/10.

## 5. Acceptance criteria

| # | Criterion | Result |
| --- | --- | --- |
| 1 | Docker Compose **or documented fallback** | **met** — fallback implemented and verified; Compose provided but not executed (Docker absent) |
| 2 | Volumes / persistent directories | **met** — `data/`, `logs/` created and git-ignored; Compose bind mounts defined; backups capture both |
| 3 | Health checks | **met** — `/health` probe, `status`, `health`, `doctor`, and a Compose healthcheck definition |
| 4 | Recovery | **met** — drill 10/10 (backup, data loss, restore, forced kill, restart, health, data survived) |
| 5 | Tests/docs/tracker updated | **met** — 17 passed, 1 skipped; this doc; tracker/README/AGENTS |
| 6 | Commit + push | **met** after this record (see tracker) |

## 6. Decisions recorded (Day 5)

1. **Fallback first.** Docker is not installed and installing it requires
   approval; the tested path must work today.
2. **Compose is target-only.** It is documented as not executed and is not
   evidence of a working container setup.
3. **Single instance, localhost-only.** No LAN exposure, no TLS, no auth in
   this layer; the core service already defaults to `127.0.0.1`.
4. **Zip backups of `data/` + `logs/`, timestamped UTC**, stored under the
   git-ignored `backups/`.
5. **Restore is path-safe and additive by default.** It extracts archived
   files and refuses entries that escape the repo root. Plain `restore` does
   not delete newer files; `restore --full` does, after stashing them in a
   pre-restore zip.
6. **Tracked PID + log file** in git-ignored `tmp/` and `logs/`; the service
   command is the same uvicorn invocation used in Day 3.
7. **Graceful stop first.** `stop` requests termination (SIGTERM, or `taskkill`
   without `/F` on Windows) and only forces after a timeout. The Windows
   polite path is best-effort and is documented as such.

## 7. Known gaps / next

- Docker Compose is **not executed**; container startup, networking, and
  volumes remain unverified until Docker is installed/approved.
- The core service is stateless, so this recovery covers the process and files,
  not application state (Day 8 adds persistent memory).
- No scheduled/automated backups (Day 19), no log rotation, no backup
  encryption, and no restore-drill automation beyond `drill`.
- Plain restore is additive; `restore --full` replaces data/logs, but a full
  disaster-recovery sync policy is still undocumented.
- POSIX graceful stop is covered by a test; Windows graceful stop is
  unverified (taskkill best-effort, then force).
- Next: Day 6 — Obsidian vault initialization (non-destructive, preserves
  existing notes).

## 8. Reproduce

```powershell
# from the repository root
.venv\Scripts\python.exe scripts/infra.py doctor
.venv\Scripts\python.exe scripts/infra.py up
.venv\Scripts\python.exe scripts/infra.py status
.venv\Scripts\python.exe scripts/infra.py health
.venv\Scripts\python.exe scripts/infra.py backup
.venv\Scripts\python.exe scripts/infra.py restore
.venv\Scripts\python.exe scripts/infra.py restore --full
.venv\Scripts\python.exe scripts/infra.py restart
.venv\Scripts\python.exe scripts/infra.py drill
.venv\Scripts\python.exe scripts/infra.py stop
```

Run the test suite with `.venv\Scripts\python.exe -m pytest -q`.

## 9. Next

Day 6 — initialize the Obsidian vault on E: non-destructively, preserving any
existing notes, and record the vault layout and safety checks.
