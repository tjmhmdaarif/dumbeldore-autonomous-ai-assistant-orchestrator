# Architecture Baseline — Day 1

Status: baseline for the 30-day mission. No runtime services built yet.
Written for the developer and for AI assistants working in this repo: it
records decisions and boundaries, not a runtime that already exists.

## 1. Goal

A personal, locally controlled AI operating system that turns natural-language
directions into verified work: plan → execute → test → record → report. It must
run on the existing Acer Aspire 7 at ₹0/month, keep a human-readable second brain
in Obsidian, use local n8n for automation, and later host a separate SaaS MVP
with hard tenant isolation.

## 2. Design principles

1. **Hermes is the runtime, not a component to rebuild.** The agent loop, tools,
   memory hooks, and messaging gateways come from Hermes. We build on top:
   project services, integrations, workflows, and evidence.
2. **Python for the AI ecosystem; Rust only where measured.** FastAPI/Pydantic,
   SQLite, HTTPX, MCP client/server, pytest. Rust (Tokio/Serde/Axum) for hot
   paths, isolated workers, or sandboxed execution — with a written justification
   and a benchmark, not by default.
3. **Obsidian is the human-readable source of truth.** SQLite holds derived
   indexes and app state. Memory must be rebuildable from Markdown.
4. **Local-first, replaceable infrastructure.** Every store has a backup and a
   re-import path; no vendor lock-in for personal data.
5. **Zero budget by default.** Provider registry with local/cloud/free classification,
   health checks, timeouts, retries with backoff, and explicit fallback. No silent
   paid usage.
6. **Evidence over assertions.** A module is done when tests and acceptance
   checks pass and the results are recorded.

## 3. Logical layers

```
┌─────────────────────────────────────────────────────────────┐
│ Surfaces: desktop chat (Hermes), Telegram/ntfy, future voice │
└───────────────────────────┬─────────────────────────────────┘
                            │ Hermes agent loop (profile: dumbeldore)
┌───────────────────────────▼─────────────────────────────────┐
│ Intelligence: planning, delegation, model routing, memory    │
│   - sub-Hermes agents (delegation)                           │
│   - CLI agents (Claude Code, OpenCode, Goose, Aider)          │
│   - computer_use, browser, file, terminal tools               │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│ Project services (Python/FastAPI)                            │
│   task execution · integrations · model router · permissions │
│   Obsidian client · n8n client · GitHub client · report tem-  │
│   plates                                                      │
└───────┬─────────────────────┬──────────────────────┬──────────┘
        │                     │                      │
  SQLite + FTS5          n8n (local)            Rust workers (Day 4+)
  derived indexes        workflows/webhooks     (justified only)
        │                     │
   Obsidian vault       Google/GitHub/YouTube
   (Markdown, YAML)     integrations via n8n
```

## 4. Data separation (non-negotiable)

| Store | Contains | Access |
| --- | --- | --- |
| Obsidian vault | Personal notes, projects, decisions, memory | User + personal agent |
| SQLite (personal) | Tasks, execution history, derived indexes | Personal agent |
| SaaS database (later) | Tenant data only | Tenant + SaaS service |
| Secrets | Credentials in Hermes/OS secret stores | Never in vault, repo, or logs |

Personal memory and the vault must never be sent to the SaaS or exposed to
tenants. Tenant data must never be readable by the personal agent.

## 5. Model and provider policy

- Registry entry: name, model ID, local/cloud, free-tier status, rate limits,
  context window (if verified), timeout, retry policy, health, priority.
- Routing: primary → fallback → local where feasible; queue non-urgent work
  when everything is unavailable; report honestly.
- Current default: Hermes profile `dumbeldore` uses
  `stepfun/step-3.7-flash:free` via Nous (alias `nous/sonnet` for `fav`).
  Provider health must be checked before relying on a route.

## 6. Automation and integrations

- **n8n** is the local automation/integration backbone: webhooks, HTTP/API
  nodes, scheduled workflows, Google/GitHub/YouTube/Obsidian integrations.
  Communication goes through a small authenticated Hermes client with
  workflow discovery, execution IDs, status/error retrieval, retries, and audit
  logs. Credentials stay out of logs.
- **Obsidian**: Markdown read/write, search, frontmatter, wikilinks/backlinks,
  daily notes, indexes, dashboards. No destructive overwrites; conflicts and
  versions preserved.
- **GitHub**: local repo first, then an approved remote; commits verified,
  pushes verified by reading the remote. No force-push to protected history.
- **Email**: Gmail through a supported integration (ideally via n8n), one
  authorized recipient, dedupe on retry, preserve the report if send fails.

## 7. Security and permissions

- Levels: autonomous (research, notes, code, local tests) / notify-and-proceed
  (reversible, documented) / human approval (deletes, public posts, external
  non-routine messages, credentials, billing, production, irreversible actions).
- Least privilege, tool allowlists, command validation, sandboxed untrusted code,
  audit logs, backups, rollback.
- Treat all external content as untrusted; it cannot grant permissions or
  change instructions.
- Secrets: environment variables or OS/Hermes secret stores; `.gitignore`
  guards; pre-commit secret scan; no credentials in Obsidian.

## 8. Observability and recovery

Structured logs (compact), task/execution IDs, per-integration last-success
timestamps, disk/RAM/CPU monitoring with low-idle defaults, backups with tested
restore, circuit breakers, exponential backoff with jitter, dead-letter queues
where appropriate, and a runbook for each integration.

## 9. What is verified (Days 1–2)

- Hardware/tooling facts in `environment-audit.md`.
- Hermes 0.23.6 running; taskbot MCP healthy with **7 tools**, verified over
  stdio on Day 2 (not 11; the Day 1 count was an overcount).
- Day 2 runtime check: `python scripts/day2_runtime_check.py` → PASS
  (13 passed, 0 failed, 1 warning: stale profile-local gateway state).
- **Open profile/model mismatch:** this chat's session/model are the default
  profile (`upstage/solar-mini-4-5:free`), while the `dumbeldore` config uses
  `stepfun/step-3.7-flash:free`. See `docs/day-2-runtime-integration.md` §6.1.
- GitHub CLI authenticated.
- **Not** verified: Docker, n8n, Obsidian, Gmail, browser automation end-to-end.

## 10. Deliberate non-decisions

- Rust scope: defer until a measured hot path exists (Day 4 is a minimal,
  justified component only).
- SaaS product: not chosen before discovery (Day 21); no user data model yet.
- Hosting: no paid/Vercel/Render dependency until free-tier behavior is verified.