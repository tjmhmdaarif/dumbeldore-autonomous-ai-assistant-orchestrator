# ADR-0001: n8n runtime — Docker vs npm

- **Status:** Accepted — 2026-12-06
- **Deciders:** user + Dumbeldore
- **Related:** Day 1 audit, Day 5 (infrastructure), Day 10 (n8n integration)

## Context

The mission requires a local n8n instance as the automation backbone (Day 10),
with the option to add more services later (API, Postgres, Rust workers) and to
scale. Docker is **not installed**; n8n is **not installed**; C: has ~41 GiB free
and E: ~65 GiB. Budget is ₹0/month.

Options:

1. **Docker Desktop + WSL2**, n8n in a container, data in a named volume,
   services orchestrated with Compose.
2. **`npm i -g n8n`** on the host, running as a Node process.

## Decision

**Docker (Docker Desktop with WSL2), with n8n data and images on E:**.
Use the npm install only as a documented fallback if Docker cannot be installed
(admin/WSL2 restrictions) or refuses to run.

## Rationale

- **Clean divisions:** n8n is isolated from the host Node/Python toolchain and
  from future services; each service gets its own container, network, volume, and
  logs. This matches the mission's "replaceable infrastructure" rule.
- **Future scaling:** Compose makes adding Postgres, a FastAPI service, or a Rust
  worker a declarative change instead of manual global installs. Same image,
  same port contract, reproducible on another machine.
- **Reproducibility/rollback:** pin the n8n image tag; export workflows into the
  repo; volumes are backed up; removal is `compose down` (data preserved until
  explicitly deleted).
- **No global state:** npm global installs share a Node prefix with other tools,
  complicate upgrades, and make per-service versions hard to reason about.

## Constraints and consequences

- Install size and WSL2 disk use are real: plan Docker's disk image on **E:**,
  keep C: headroom, and monitor before pulling large images.
- Docker Desktop must be installed (Day 5), WSL2 enabled, and the n8n container
  bound to `127.0.0.1:5678` only — not exposed to the network.
- Secrets live in an env file outside the repo (git-ignored), never in Compose
  files committed to git.
- Workflows are exported as JSON into `automation/workflows/` so they survive
  container rebuilds and can be reviewed in git.
- Fallback: if Docker is unavailable, install n8n via npm, keep its data in a
  dedicated directory, and document the single-service commands. Revisit Docker
  when a second service appears.
- Rollback: stop/remove the container; the volume and exported workflows remain.

## Verification (when implemented)

1. `docker compose config` validates.
2. `GET /healthz` (or the n8n ping endpoint) returns success.
3. A test workflow is created and triggered; execution ID and status are
   retrieved through the authenticated API.
4. Stopping and restarting the container preserves workflow data.
5. No secrets appear in logs or the repo.