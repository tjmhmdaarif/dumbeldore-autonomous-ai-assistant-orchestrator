# Day 3 — Python Core Service

**Date:** 2026-12-11 (IST)
**Status:** Complete; pushed to GitHub (`main`).
**Module:** a minimal FastAPI + Pydantic core service with health, config,
JSON logging, and a test suite.

**Evidence:** `services/core/` (5 modules), `tests/` (3 files, 9 tests),
`requirements.txt`, `tests/.gitignore`, this document.
The live service was started with `uvicorn` and probed over HTTP; the test suite
passes with `9 passed in 1.84s`.

## 1. Result

- A working Python core service: FastAPI app factory, Pydantic settings,
  JSON logs, `/`, `/health`, and OpenAPI/Swagger UI.
- 9 tests pass: 3 health, 4 config, 2 logging. The suite is clean (no warnings
  with the installed `httpx2`).
- A live server (`127.0.0.1:8010`) started with
  `CORE_ENVIRONMENT=production CORE_LOG_LEVEL=DEBUG` answered:
  - `GET /` → 200, `{"service":"dumbeldore-core","version":"0.3.0","environment":"production"}`
  - `GET /health` → 200, status `ok`, UTC timestamp, production environment
  - `GET /docs` → 200
  - `GET /redoc` → 404 (Redoc is not mounted; Swagger UI only)
- Startup logs are JSON with UTC millisecond timestamps; the app logs
  `core service starting` and `core service ready`.
- `python -m compileall -q services tests` is clean.

The service is localhost-only by default (`CORE_HOST=127.0.0.1`,
`CORE_PORT=8000`). It has no database, auth, or secrets yet; those are later
modules.

## 2. What was built

### `services/core/main.py`

- `create_app(settings: Settings | None = None)` — a testable app factory.
  Explicit settings override the environment, and the default reads `CORE_*`
  variables (or a local `.env`, which is git-ignored).
- FastAPI metadata: title `dumbeldore-core`, version `0.3.0`, description,
  and `app.state.settings`.
- Lifespan: logs start/ready/stop; startup and shutdown are logged.
- `GET /` returns `RootResponse` (`service`, `version`, `environment`).
- `GET /health` returns `HealthResponse` (`status` ok|ready, `app`, `version`,
  `environment`, UTC `time`).
- `/docs` and `/openapi.json` are gated by `CORE_DOCS_ENABLED`; Redoc is not
  mounted. In the default development profile, docs are enabled.

### `services/core/config.py`

- `Settings` (pydantic-settings, prefix `CORE_`):
  - `app_name` (default `dumbeldore-core`)
  - `environment` (literal: `development`, `staging`, `production`)
  - `log_level` (literal: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`)
  - `host` (default `127.0.0.1`), `port` (1–65535)
  - `version` (default `0.3.0`)
  - `docs_enabled` (default `true`)
- `get_settings()` — a plain factory (no process-wide cache), so tests and
  the app can build fresh settings deterministically.
- Invalid values fail fast with pydantic validation errors (tested).

### `services/core/logging.py`

- `JsonFormatter` — one JSON object per record with `ts` (UTC ISO-8601 with
  milliseconds), `level`, `logger`, `message`, and `exc_info` when present.
  Timestamps are UTC; the live log shows `+00:00`.
- `setup_logging(level)` — configures the root logger and the
  `dumbeldore.core` logger once, with a `StreamHandler` marked
  `_dumbeldore_core_handler`; repeated calls do not duplicate handlers.
- The service logs structured startup/shutdown events, including the config
  values (no secrets are present in the settings yet).

### `services/core/schemas.py`

- `RootResponse` — `service`, `version`, `environment`.
- `HealthResponse` — `status` (`ok`|`ready`), `app`, `version`, `environment`,
  `time` (datetime, serialized as UTC ISO-8601).
- Pydantic models keep the API contract explicit; the tests assert the JSON.

### `services/core/__init__.py`

- Package marker and `__version__ = "0.3.0"`.

### `requirements.txt`

- Runtime: `fastapi`, `uvicorn[standard]`, `pydantic-settings`.
- Test/tooling: `pytest`, `httpx` (generic HTTP client), `httpx2` (the
  successor used by the installed Starlette `TestClient`; it removes the
  `httpx`/`starlette.testclient` deprecation warning).

### `tests/`

- `test_health.py` — `/` payload, `/health` fields/UTC time, and docs-off
  behavior (`/docs` and `/redoc` → 404, `/health` still 200).
- `test_config.py` — defaults, port range validation, environment literals,
  log-level literals.
- `test_logging.py` — JSON fields, UTC `ts`, and idempotent handler setup.

### `.env.example`

- Core variables (`CORE_APP_NAME`, `CORE_ENVIRONMENT`, `CORE_LOG_LEVEL`,
  `CORE_HOST`, `CORE_PORT`, `CORE_VERSION`, `CORE_DOCS_ENABLED`), names only.
- `.gitignore` already ignores `.env` and `.venv/`; no secrets are tracked.

## 3. Acceptance criteria

| # | Criterion | Evidence | Result |
| --- | --- | --- | --- |
| 1 | FastAPI app with Pydantic models | `create_app`, schemas, OpenAPI | met |
| 2 | Health endpoint with stable JSON | `/health` 200; 3 tests | met |
| 3 | Config via `CORE_*` env/validation | defaults + invalid values; 4 tests | met |
| 4 | JSON logging, startup/shutdown | live log lines; 2 tests | met |
| 5 | Tests passing | `9 passed in 1.84s` | met |
| 6 | Live server smoke | `/`, `/health`, `/docs` 200; `/redoc` 404 | met |
| 7 | Docs/tracker/roadmap/README/AGENTS/setup updated | this doc + files | met |
| 8 | Commit + push to GitHub | Day 3 commit; `origin/main` @ Day 3 commit | met after push |

## 4. Verification evidence

**Environment**

- Project venv: `C:\Users\muham\Projects\hermes-personal-ai\.venv`, Python
  3.13.18 (created with `uv venv`; the repo's system Python is 3.13.5 and the
  Hermes runtime is 3.14.9).
- Installed: FastAPI 0.167.0, Starlette 1.10.0, Pydantic 2.14.4,
  pydantic-settings 2.16.4, uvicorn 0.56.0, pytest 8.4.2, httpx 0.28.1,
  httpx2 2.18.1.

**Tests**

```
.venv\Scripts\python.exe -m pytest -q
.........                                                                [100%]
9 passed in 1.84s
```

No warnings with `httpx2` installed.

**Live server**

```
CORE_ENVIRONMENT=production CORE_LOG_LEVEL=DEBUG .venv\Scripts\python.exe -m uvicorn services.core.main:app --host 127.0.0.1 --port 8010
```

```
GET /:       (200, '{"service":"dumbeldore-core","version":"0.3.0","environment":"production"}')
GET /health: (200, '{"status":"ok","app":"dumbeldore-core","version":"0.3.0","environment":"production","time":"2026-12-11T17:45:43.499639Z"}')
GET /docs:   200
GET /redoc:  404
```

Server log (JSON):

```
{"ts": "2026-12-11T17:45:42.752+00:00", "level": "DEBUG", "logger": "asyncio", "message": "Using proactor: IocpProactor"}
{"ts": "2026-12-11T17:45:42.910+00:00", "level": "INFO", "logger": "dumbeldore.core", "message": "core service starting"}
{"ts": "2026-12-11T17:45:42.910+00:00", "level": "INFO", "logger": "dumbeldore.core", "message": "core service ready"}
```

`/redoc` 404 is by design: only `/docs` and `/openapi.json` are mounted; Redoc
is not. The live probe used `CORE_ENVIRONMENT=production`, which is why the
responses say `production`.

**Static checks**

- `python -m compileall -q services tests` → clean.
- No tracked secrets; `.env` is ignored; `.venv/` is ignored.

## 5. Decisions

1. **Localhost-first.** `CORE_HOST` defaults to `127.0.0.1`; the service is not
   exposed on the LAN without an explicit setting. Day 5 will add documented
   deployment/recovery rules.
2. **Docs on by default, off with one flag.** `/docs` and `/openapi.json` are
   enabled in development; `CORE_DOCS_ENABLED=false` disables them and the
   test asserts 404s. Redoc is intentionally not mounted.
3. **JSON logs to stdout.** Structured, UTC, millisecond timestamps; the
   formatter is independent of the app. No log rotation/file sink yet (later
   days or infrastructure work).
4. **Ranges, not pins.** `requirements.txt` uses version ranges for upgrade
   paths; the venv records exact versions. A lock file can be added if the
   team wants reproducible installs.
5. **Python 3.13.18 in the project venv.** `uv` is the installer; the repo
   does not require the Hermes runtime's pip-less Python.
6. **`/redoc` not mounted.** Swagger UI is the documented API surface; adding
   Redoc later is a small change if the developer wants it.

## 6. Known gaps / next

- No persistence/database (planned Day 8), auth/secrets (later security work),
  Docker (Day 5), rate limiting/request limits, or n8n/Obsidian integration.
- The service is intentionally small; the next module should add the Rust
  execution foundation (Day 4) before scaling the core.
- Before Day 4, decide whether the core needs a persistence boundary now or
  should stay stateless until Day 8.

## 7. Reproduce

```powershell
# from the repository root
uv venv .venv --python 3.13
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn services.core.main:app --reload
.venv\Scripts\python.exe -m pytest -q
```

The repo's `python` on PATH may be the Hermes runtime (pip-less); use the
venv interpreter for the project. The app is reachable at
`http://127.0.0.1:8000/health` by default.

## 8. Next

Day 4 — Rust execution foundation: a minimal, justified component (benchmark
and docs), with the core service left untouched unless a measurement requires
it.
