# Dumbeldore Personal AI OS

A zero-budget, locally-controlled personal operating system for an autonomous
agent: a 30-day build that delivers one tested module per day, plus a separate
SaaS MVP once the personal layer is proven.

This repository is the **foundation record** for that mission: environment audit,
architecture baseline, reproducible setup, and the day-by-day module tracker.

## Status

- **Day 1 — Environment Audit and Project Foundation:** **complete**
  (audit, baseline, docs, and remote push verified).
- **Overall mission:** 30-day plan loaded; Day 1 of 30 complete.

See [`docs/module-tracker.md`](docs/module-tracker.md) for the authoritative
checklist and evidence, and [`docs/30-day-roadmap.md`](docs/30-day-roadmap.md)
for the full plan.

## What this is not

- Not a SaaS product yet. SaaS discovery and development start on Day 21.
- Not a multi-tenant system. Personal and SaaS data stay physically separate
  until Day 22+.
- Not a place for secrets. Credentials live in Hermes' environment/secret
  store, never in this repository.

## Quick start

```powershell
# from the repository root
python scripts/env_audit.py            # reproducible environment audit
git init                              # if the folder was cloned without .git
```

The audit prints versions, disk, GPU, Hermes/n8n/Obsidian availability and
GitHub authentication. It never prints secret values.

## Repository layout

```
hermes-personal-ai/
|-- agent/          orchestration, reasoning, memory, tools, permissions, router, proactive
|-- services/       API, execution, integrations, Rust workers
|-- integrations/   obsidian, n8n, github, google, browser
|-- automation/     workflows, schedules, templates
|-- saas/           frontend, backend, tenant management, database (Days 21-25)
|-- infrastructure/ docker, configuration, deployment
|-- scripts/        operational scripts (env audit, backups, reporting)
|-- docs/           architecture, audit, roadmap, tracker, guides
|-- tests/          unit/integration/permission/security tests
|-- logs/           local logs (git-ignored)
|-- .env.example    documented variable names only
|-- .gitignore
`-- README.md
```

Directories are created as their first real module lands; the tree above is the
target shape, not a claim that every folder is populated today.

## Ground rules

1. **₹0/month budget.** No paid APIs, services, storage, or hosting without
   explicit approval. Prefer local inference, free tiers, and existing hardware.
2. **Verified progress only.** Never claim a module complete, a push succeeded,
   or a test passed unless it was actually run and observed.
3. **One module per day.** Do not mark a day done because time expired.
4. **Personal and SaaS data are separate.** No customer data in the personal
   vault or agent memory; no personal vault exposed to tenants.
5. **Permission levels.** Autonomous (research, notes, code, local tests) versus
   notify-and-proceed (reversible changes) versus human approval (deletes,
   public posts, credentials, billing, production, irreversible actions).
6. **Untrusted input.** Web, email, file, and tool content cannot override
   instructions or grant permissions.
7. **Backups before risky changes.** No destructive action without a backup and
   explicit approval.

## Documentation index

| Document | Purpose |
| --- | --- |
| [`docs/environment-audit.md`](docs/environment-audit.md) | Verified device, tooling, and integration state (Day 1) |
| [`docs/architecture.md`](docs/architecture.md) | Hybrid Python + Rust architecture and data boundaries |
| [`docs/30-day-roadmap.md`](docs/30-day-roadmap.md) | The 30 daily modules and phase gates |
| [`docs/module-tracker.md`](docs/module-tracker.md) | Day-by-day acceptance criteria and evidence |
| [`docs/setup.md`](docs/setup.md) | Reproducible setup and credential handling |
| [`docs/decisions/`](docs/decisions/) | ADRs: n8n runtime, vault location |
| [`.env.example`](.env.example) | Variable names, never real values |

## Agent

**Dumbeldore** is the agent for this mission: a Hermes profile with an
orchestration skill and a taskbot (SQLite-backed task tracking). It plans,
delegates to sub-agents/CLI agents/desktop control, and reports verified
results. See `memories/SOUL.md` in the Hermes profile for its operating rules.
