# 30-Day Roadmap — one testable module per day

Budget: ₹0/month. Hard constraint: one module per day, done only when its
acceptance criteria pass. Status key: ✅ done · 🟨 in progress · ⬜ not started.

## Phase 1 — Foundation (Days 1–5)

| Day | Module | Status |
| --- | --- | --- |
| 1 | Environment audit, project repo, architecture baseline, setup docs | ✅ |
| 2 | Hermes runtime integration: verify tools/permissions, execute an authorized test task | ✅ |
| 3 | Python core service: FastAPI + Pydantic, health, config, logging, tests | ✅ |
| 4 | Rust execution foundation: minimal justified component + benchmark + docs | ⬜ |
| 5 | Local infrastructure: Docker Compose (or documented fallback), volumes, health checks, recovery | ⬜ |

## Phase 2 — Memory and automation (Days 6–10)

| Day | Module | Status |
| --- | --- | --- |
| 6 | Obsidian vault initialization (non-destructive, preserve existing notes) | ⬜ |
| 7 | Obsidian integration: read/write, search, frontmatter, wikilinks, safe updates | ⬜ |
| 8 | Persistent memory: SQLite schema, conversation/project context, retrieval, backups | ⬜ |
| 9 | Hybrid retrieval: keyword + metadata + link-aware, optional lightweight semantic, scoring/attribution | ⬜ |
| 10 | n8n integration: install/connect, authenticated client, one test workflow, status verified | ⬜ |

## Phase 3 — Autonomy and integrations (Days 11–15)

| Day | Module | Status |
| --- | --- | --- |
| 11 | Model router: provider registry, timeouts, retries/backoff, fallback, health | ⬜ |
| 12 | Tool execution and permission engine: registry, levels, validation, approvals, audit | ⬜ |
| 13 | GitHub integration: status, commit prep, push verification, commit hashes, secrets protection | ⬜ |
| 14 | Gmail/email reporting: authorized account, daily report template, verified delivery | ⬜ |
| 15 | Google ecosystem: evaluate Drive/Docs/Calendar/Keep/NotebookLM, implement the highest-value supported ones | ⬜ |

## Phase 4 — Proactive intelligence (Days 16–20)

| Day | Module | Status |
| --- | --- | --- |
| 16 | n8n automation library: daily report, GitHub notifications, Obsidian sync, reminders, research capture | ⬜ |
| 17 | Browser/research intelligence: search, summarize, source capture, safe Obsidian writes, untrusted-input handling | ⬜ |
| 18 | Proactive task manager: priorities, deadlines, overdue/blocker detection, recommendations | ⬜ |
| 19 | Scheduled intelligence: daily briefing, evening summary, weekly review, no duplicates, survives restarts | ⬜ |
| 20 | Learning automation: YouTube capture, metadata/transcripts where supported, linked learning notes, progress dashboards | ⬜ |

## Phase 5 — SaaS development (Days 21–25)

| Day | Module | Status |
| --- | --- | --- |
| 21 | SaaS discovery/validation: score candidates, recommend one, obtain approval before building | ⬜ |
| 22 | SaaS foundation: frontend/backend, schemas, auth architecture, API contracts, Docker, data separation | ⬜ |
| 23 | Core SaaS feature: primary user journey end to end with the AI workflow | ⬜ |
| 24 | Multi-tenant isolation: tenant ID, authorization boundaries, usage limits, cross-tenant tests | ⬜ |
| 25 | UX and deployment prep: onboarding, settings, error states, deploy config, free-tier verification | ⬜ |

## Phase 6 — Hardening and delivery (Days 26–30)

| Day | Module | Status |
| --- | --- | --- |
| 26 | Security audit: secrets, permissions, file access, webhooks, tenant isolation, fixes | ⬜ |
| 27 | Stress/reliability: concurrency, provider failures, Docker restart, network loss, backup restore | ⬜ |
| 28 | Optimization: model routes, latency, resource use, retrieval strategy, retries/concurrency | ⬜ |
| 29 | End-to-end integration: instruction → retrieval → task → n8n → result → Obsidian → GitHub → email | ⬜ |
| 30 | Final delivery: verify critical modules, fix release blockers, docs/handover, final report, post-30 roadmap | ⬜ |

## Gates

- **Day 5:** reproducible local infrastructure; a fresh clone/setup can reach a
  running baseline.
- **Day 10:** real Hermes→n8n workflow executes and status is verified.
- **Day 15:** integrations individually tested or explicitly marked unsupported.
- **Day 20:** proactive/scheduled intelligence runs without duplicates.
- **Day 21:** product direction approved by the user before any SaaS build.
- **Day 25:** deployable MVP candidate with documented setup.
- **Day 30:** working personal agent + deployable MVP + explicit limitations list.

## Rules

1. Work only on the current module unless a critical dependency requires otherwise.
2. Tests before "done"; no regressions left behind.
3. Update the tracker and Obsidian project record after each module.
4. Commit with conventional messages; verify pushes before reporting them.
5. If GitHub/email fails, keep local work and report pending status.
6. Document unfinished work; never conceal it.