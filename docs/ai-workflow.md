# Working with AI in this repo

This repo is built with an AI assistant. The goal is a working system and an
honest record, not fast-looking text. These are the working rules for that
collaboration.

## The loop

1. **Brief.** Give the goal, why it matters, constraints, files in scope, and
   acceptance criteria. For multi-step work, ask for a plan first.
2. **Plan.** The assistant restates the approach, the files it will touch, and
   the risk. You correct scope before code.
3. **Implement.** Small, reviewable changes. Prefer the smallest diff that
   satisfies the criteria.
4. **Verify.** Run the relevant commands/tests. Capture real output. If a tool
   is missing, say so; do not substitute a plausible result.
5. **Record.** Update the tracker and docs with what changed, what passed, and
   what is unfinished.
6. **Review and commit.** You review the diff; the assistant commits with a
   conventional message. Push only when authorized.

## How to brief the assistant

Copy this and fill it in:

```
Goal: ...
Why now: ...
In scope: files/modules ...
Out of scope: ...
Constraints: budget ₹0, no new paid services, Windows, disk limits ...
Acceptance: ... (checkable)
Done when: ... (commands/tests)
```

Keep acceptance criteria checkable ("`pytest` passes", "endpoint returns X",
"audit script runs clean"), not "make it good".

## What to ask for

- A plan and a file list before multi-step changes.
- Exact commands to run, not assumptions that they work.
- A diff summary and a risk note before committing.
- Tests with the code, not after the day ends.
- A short "what I could not verify" section every time.

## Review checklist (you)

- [ ] Diff matches the brief; no unrelated changes.
- [ ] Acceptance criteria are actually met, not asserted.
- [ ] Tests/commands were run; output is recorded.
- [ ] No secrets, `.env`, credentials, or local data in the diff.
- [ ] Docs/tracker updated; unfinished work documented.
- [ ] Commit message is conventional; push is authorized.

## Evidence format

Record: date, module, what changed, commands run, result (pass/fail/error),
commit (if any), and limitations. Example:

```
Day 1 — audit
Commands: python scripts/env_audit.py
Result: pass; C: 41 GiB free, E: 65.1 GiB free; Docker/n8n absent
Limitation: n8n/Obsidian/Gmail not exercised (not installed/configured)
Commit: <sha>
```

## Commit and push protocol

- Commit locally with a conventional message after a coherent, verified step.
- Push only when the developer approves that remote and that step. Never
  force-push or rewrite shared history.
- If the push fails (auth, permissions, divergence), keep the local commit and
  report the blocker; do not force around it.

## Failure handling

- Identify the failing component; capture the error, not a guess.
- Try safe recovery (retry, alternate local path, documented fallback) and
  report what happened.
- If a change could lose work, stop, back up, and ask.
- Never hide a failing check to keep a schedule.

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| Tool "not found" | PATH/version; use the full path or the correct launcher (`py`, `hermes`) |
| Disk full / slow | C: vs E: usage; Docker images; remove what is not needed |
| Provider error | Check the provider key/route and the model ID; fall back per the registry |
| Git push rejected | Auth/permissions/divergence; pull/remote state before retrying |
| Tests fail on clean machine | Setup doc gaps; record the missing step and fix docs |