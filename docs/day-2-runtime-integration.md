# Day 2 — Hermes Runtime Integration

**Status:** Complete; pushed to GitHub (`main` @ `99618ff`).
**Date:** 2026-12-07 (IST)
**Module:** Verify the Hermes runtime surface and permissions; establish the project
execution environment; execute one authorized end-to-end test task with recorded
results.
**Evidence:** `scripts/day2_runtime_check.py` (new),
`tmp/day2-runtime-check/result.json` (git-ignored), this doc.

## 1. Result

`python scripts/day2_runtime_check.py` → **RESULT: PASS** (13 passed, 0 failed,
1 warning; 32 seconds). The warning is the profile-local gateway state being
stale; the default gateway is alive and lists `dumbeldore` among the profiles it
serves. The taskbot MCP responds with 7 tools and `no tasks`. The smoke task
produced the expected result and a stable SHA-256, and the tracked tree was
unchanged before and after (the check does not require a pre-clean tree).

The important caveat: these checks pass for the Hermes installation and the
taskbot server, but they do **not** prove this chat is running under the
`dumbeldore` profile/config. See §6.1.

## 2. Acceptance criteria

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Runtime inventory recorded | met | §3 |
| 2 | Tools/permissions verified | met | §3, §4, §5 |
| 3 | Project execution environment established | met | §3, §5 (Python 3.14.9, stdlib-only, no new deps) |
| 4 | Authorized end-to-end test task executed and recorded | met | §5 |
| 5 | Docs/tracker updated | met | this doc, `docs/module-tracker.md`, `docs/30-day-roadmap.md`, README |
| 6 | Commit created | met with the Day 2 commit | `git log --oneline -- docs/day-2-runtime-integration.md` |

The push is authorized and completed: merge `99618ff` brought the Day 1 rework,
Day 2, and profile-decision commits together with the remote rename `c2a7fc9`;
`origin/main` is `99618ff` and the working tree is clean (§6.7).

## 3. Runtime inventory

### 3.1 Hermes / profile

| Item | Verified value |
| --- | --- |
| Hermes version | `v0.23.6+1769.gd98a2ed` (2026.9.24), stable, local `d98a2edff309` |
| Python (check) | 3.14.9, at `C:\Users\muham\AppData\Local\hermes\installs\4a1fe4b05fca0404\environments\61f33a4bd798444d886748d0b177ff36\venv\Scripts\python.exe` |
| OpenAI SDK | 2.54.0 (from `hermes --version`) |
| `active_profile` flag | `dumbeldore` (`C:\Users\muham\AppData\Local\hermes\active_profile`) |
| This chat session | `local-83b3b64b...`, 225 messages / 122 tool calls, stored in the **default** profile `state.db` |
| Model on this chat (runtime log) | `upstage/solar-mini-4-5:free` |
| `dumbeldore` profile model | `stepfun/step-3.7-flash:free` via `nous`; alias `fav: nous/sonnet` |
| Profile toolsets | 18 CLI toolsets: browser, clarify, code_execution, computer_use, connections, cronjob, delegation, file, image_gen, memory, session_search, skills, stt, terminal, todo, tts, vision, web |
| Wake word / STT / TTS | sherpa "dumbeldore" @0.5; local STT; Edge TTS `en-US-AriaNeural` |
| MCP server | `dumbeldore-taskbot`, stdio, 7 tools (below) |
| Taskbot DB | `skills/dumbeldore/taskbot.db`, 0 tasks |
| Voice | configured, not mic-tested; no cron jobs |

The default profile's config has **no `mcp_servers` block** and its model is
`upstage/solar-mini4:free`. The dumbeldore profile's config has the taskbot MCP
and the stepfun model. The session advertises profile `dumbeldore` and exposes
the taskbot tools, but the chat's model is the default model. This is the
profile/model mismatch documented in §6.1.

### 3.2 Taskbot MCP — verified by `tools/list`, not by counting claims

Started the server with the interpreter named in `config.yaml` and spoke MCP over
stdio:

- `initialize` → server `dumbeldore-taskbot`.
- `tools/list` → exactly 7 tools:
  1. `taskbot_create_task`
  2. `taskbot_get_task`
  3. `taskbot_list_tasks`
  4. `taskbot_set_status`
  5. `taskbot_spawn`
  6. `taskbot_report`
  7. `taskbot_status`
- `taskbot_status` → `no tasks` (isError false).
- `taskbot_list_tasks` → `no tasks`.
- DB: `skills/dumbeldore/taskbot.db`, 0 rows in `task`.

**Correction:** the Day 1 note said the taskbot registers 11 tools. The server's
`tools/list` returns 7. The 11 appears to have included MCP meta/helpers or was
an overcount. The tracker and architecture note are corrected in §7.

### 3.3 Gateways

| Gateway | State |
| --- | --- |
| Default gateway (`HERMES_HOME` root) | PID 3820, `gateway_state=running`, updated 2026-12-07T17:04Z, `active_agents=1`, `served_profiles=[default, brainomania, dumbeldore, friday]`, Telegram/ntfy connected |
| `dumbeldore` profile-local gateway | State file says PID 21688 `running`, last updated 2026-12-04T20:29Z; **PID 21688 is not alive** (`tasklist` no match). Stale profile-local state; the default gateway is the live multiplex gateway. |
| Multiplexity note | Default and dumbeldore share `TELEGRAM_BOT_TOKEN`; one token can serve only one gateway. The default gateway lists `dumbeldore` as served, but the profile-local gateway is not independently running. |

## 4. Permissions and scope

- The profile config has no explicit allow/deny overrides. Repo policy
  (`AGENTS.md`) applies: autonomous for docs/code/local tests/reversible edits/
  local commits; notify-and-proceed for reversible config/automation; ask first
  for deletes, public posts, external non-routine messages, credential or
  security-policy changes, billing/production, irreversible actions, new remotes,
  and force-pushes.
- The Day 2 check used: read-only commands; writes only under git-ignored
  `tmp/day2-runtime-check/`; a child-process compute task; `git diff`,
  `git ls-files`, `git check-ignore`, `git status`; and a local MCP stdio probe.
- It did **not**: install packages, start services, call the network/model API,
  read secrets, commit or push, delete tracked files, or modify the vault.
- Scope guard: tracked tree unchanged before/after (passes with or without
  pre-existing edits); no forbidden tracked files; `.env` ignored.
- The check writes only under `tmp/`. The Day 2 documentation and tracker edits
  are separate, reviewed changes.

## 5. Authorized test task

**Task (from the Day 2 module and the developer's "do day 2 tasks"):** From the
repo, produce a verified runtime report without modifying tracked files. The
harness must verify the runtime surface, execute a self-contained compute task,
and prove the tracked tree is untouched.

**Harness:** `scripts/day2_runtime_check.py` (stdlib only).

**Smoke task:** write `input.json` with `[3,1,4,1,5,9,2,6]`; run a child
`compute.py`; verify `output.json` is
`{"count": 8, "sum": 31, "sum_squares": 173}`; compute its SHA-256; re-read and
confirm it is stable; clean up.

**Observed output:**

```
[PASS] repo: branch=main head=f2d3f69
[PASS] git_identity: 'aarif' <muhammmadhaslam2001@gmail.com>
[PASS] python: 3.14.9 at .../python.exe
[PASS] hermes_version: Hermes Agent v0.23.6+1769.gd98a2ed ...
[PASS] env_audit: exit=0, 1219 chars
[PASS] profile_config: expected model/provider/toolset entries present
[PASS] taskbot_command: .../python.exe
[PASS] taskbot_mcp: 7 tools; status: no tasks
[PASS] smoke_task: exit=0, output={'count': 8, 'sum': 31, 'sum_squares': 173}, sha256=5ddfdc7ced96eab8..., stable=True
[PASS] scope_guard: tracked_tree_clean_before=False, after=False, unchanged=True
[PASS] secrets_not_tracked: forbidden tracked files: none
[PASS] env_gitignored: .env is git-ignored
[PASS] taskbot_db: 0 task(s) in taskbot.db
[WARN] gateway: state='running', pid=21688, alive=False, platforms=telegram,ntfy

SUMMARY: 13 passed, 0 failed, 1 warning(s)
RESULT:  PASS
```

Started 2026-12-07T17:16:23Z, finished 17:16:55Z. Full evidence:
`tmp/day2-runtime-check/result.json` (git-ignored).

## 6. Findings, gaps, and follow-ups

1. **Profile/model mismatch (decision recorded; existing session not movable).**
   `active_profile` was set to `dumbeldore` (`hermes profile use dumbeldore` on
   2026-12-07), but this chat's session is in the default profile store and its
   runtime model is `upstage/solar-mini-4-5:free`; the dumbeldore config
   specifies `stepfun/step-3.7-flash:free`. Hermes does not re-assign an
   existing/running session to another profile — that is a hard limitation, not
   a setting. **Decision (2026-12-07):** run future chats under `dumbeldore`;
   start a new dumbeldore chat and reference the old one with
   `@session:default/local-83b3b64b...`. The old chat stays in default; the new
   dumbeldore chat uses the dumbeldore config/model/taskbot. Do not claim the old
   chat is now running on the dumbeldore model.
2. **Stale profile-local gateway.** The dumbeldore gateway state points at
   PID 21688, which is not alive; the default gateway (PID 3820) is running and
   lists dumbeldore among served profiles. Reconcile/restart only after the
   Telegram token multiplex issue is resolved: default and dumbeldore share
   `TELEGRAM_BOT_TOKEN`, and one token can serve only one gateway. Options: give
   dumbeldore its own bot token, or use `profile_routes`; both are
   credential/config changes requiring approval.
3. **Taskbot tool count.** 7, not 11. The Day 1 tracker/architecture note was
   corrected in §7.
4. **Taskbot spawn limitations (source-verified).** `taskbot_spawn` only supports
   `terminal`; it captures stdout via a pipe but not exit codes/completion, and a
   chatty child can block. `taskbot_report` marks a task done regardless of
   outcome. Not fixed; later day if needed.
5. **Voice unverified.** Wake word/STT/TTS are configured; no mic/speaker test.
   0 cron jobs.
6. **`memories/SOUL.md` not updated with the mission rules.** The profile
   SOUL.md is the orchestrator persona; the 30-day rules live in the repo docs.
   A write needs approval (it is a protected agent-instruction file).
7. **Repo state (resolved).** The remote rename `c2a7fc9` was merged into `main`
   as merge `99618ff`, resolving the two `README.md` conflicts: the Dumbeldore
   title plus the developer-POV text, and the current assistant paragraph over
   the stale SOUL.md line. `origin/main` is `99618ff`; the working tree is clean.
   The Day 1 rework, Day 2 check/docs, and profile-decision commit are all on
   GitHub. No force-push was used.

## 7. Corrections to Day 1 records

- `docs/module-tracker.md` Day 1 evidence: "taskbot MCP registers 11 tools" →
  "7 `taskbot_*` tools (re-verified by `tools/list` on Day 2)".
- `docs/architecture.md` §9: "taskbot MCP healthy (11 tools)" → "7 tools;
  verified over stdio on Day 2".
- The "11" was likely the count of the MCP surface including meta/helpers or an
  overcount; the domain tool count is 7.

## 8. Reproduce

```powershell
cd C:\Users\muham\Projects\hermes-personal-ai
python scripts/day2_runtime_check.py
```

Expected: `RESULT: PASS`, 13 passed / 0 failed / 1 warning (profile-local
gateway). The script is read-only except for `tmp/`; it exits non-zero on any
critical failure. No new dependencies.

## 9. Next

Day 3 — Python core service: FastAPI + Pydantic, health, config, logging,
tests. Before starting, resolve §6.1 (profile/model) and decide whether to
merge/push the Day 1+2 commits.
