# ADR-0002: Obsidian vault location

- **Status:** Accepted — 2026-12-06
- **Related:** Day 1 audit, Day 6 (vault initialization), Day 7 (integration)

## Context

The mission uses Obsidian as the human-readable source of truth. No vault exists
today. C: has ~41 GiB free; E: has ~65 GiB. The user's rule: if the vault needs
less than ~10–15 GB, C: is acceptable; otherwise use E:.

## Decision

**Create the vault on E:** (`E:\Obsidian\Personal-Second-Brain`), with a
**15 GB growth review**: if the vault (including attachments, plugins, and any
sync copies) approaches 15 GB, or C: free space drops below ~15 GiB, re-check
storage policy and migration before continuing.

## Rationale

- The vault itself will be tiny (Markdown), so the size rule alone would permit
  C:. But C: is the scarce resource on this machine: OS, tools, Docker images,
  and model caches will consume it. Putting a small, portable vault on E:
  removes a future migration and keeps C: free for the things that actually
  need space.
- E: also separates personal data from the system drive, which simplifies
  backups and makes "copy the vault to another machine" a single folder copy.
- Moving later is cheap (Obsidian re-points at the folder; git history, if any,
  travels with the folder), but doing it at the start avoids breaking links or
  plugin paths.

## Conventions

- Vault root: `E:\Obsidian\Personal-Second-Brain`.
- Markdown + YAML frontmatter only; no binary blobs except explicit attachments
  under an `attachments/` folder.
- No credentials in the vault; no generated private data outside it without
  approval.
- Backups: version the vault in a private git repo (if approved) and/or periodic
  zipped snapshots; never delete user notes without approval.
- The Day 6 initializer will create only missing folders/files and preserve
  anything already present.

## Verification (Day 6)

1. Vault opens in Obsidian with the dashboard and project index.
2. Create/update/search a note successfully.
3. Backup exists and restores to a temp location without loss.