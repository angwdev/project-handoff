---
name: project-handoff
description: Use when starting, resuming, or ending project work.
version: 0.3.0
author: angwdev, Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [handoff, sessions, multi-agent, state]
---

# Project handoff

Each project keeps its work state in plain files at the project root (not a hidden `.ai/`):

- `HANDOFF.md`: generated page. Never edit it.
- `handoff/`: the sources: `LIVE.md` (what runs now), `RULES.md` (owner rules), `streams/<ID>.md` (one per piece
  of work: `status:`, `updated:`, `## START HERE`, `## Progress`), `log.md` (append-only), `archive/` (grep, never
  load whole), `handoff.py`, `README.md`, sometimes `QUESTIONS.md`.

The script is `scripts/handoff.py` in this skill (VERSION constant). The full explanation for people is
`scripts/README.md` (copied into each project).

## When to Use

- Start of a session on a project, "resume"/"continue", or the skill is named.
- "handoff", "wrap up", "save state", end of a session.
- Work that will span sessions or parallel agents (`init`).
- Not for one-off questions with no state to carry over.

## Session start: one command, small output

From the project folder (or any folder below it):

```
python3 ~/.hermes/skills/productivity/project-handoff/scripts/handoff.py start [--stream <ID>]
```

It does everything in one call, so don't run the steps by hand:
0. No handoff in the folder or its parents: scans the project (git top level, else the folder; must have git, a
   README or a build file; never $HOME or the Hermes skills dir) and creates one with a MAIN stream holding a
   SCAN TODO + the scan. If it prints CREATED, do that TODO first. `--no-create` only reports; `scan` only prints.
1. Upgrades the project's `handoff/handoff.py` (+ README, + tests if present) when the skill's VERSION is newer.
   Project copies also upgrade themselves on every run; `HANDOFF_NO_UPGRADE=1` stops that.
2. Migrates a legacy hand-written `HANDOFF.md` or `.ai/HANDOFF.md` (verbatim copy in `handoff/archive/`, new stream
   `MAIN` with a MIGRATION TODO). If it prints MIGRATED, do that TODO before other work (see
   `references/session-flow.md`, last paragraph).
3. Re-renders when stale (never over a hand edit; it warns instead).
4. Prints the brief: LIVE head, active streams, ONE START HERE (newest stream, or `--stream`), "Open on" line of
   QUESTIONS.md, last 8 log lines, RULES (or a pointer), and plans saved after the stream was last edited.

Token rules:
- Work from the brief. Don't `read_file` the whole `HANDOFF.md`; it can be 30-80 KB.
- Open `LIVE.md` whole before changing what runs, `RULES.md` before host changes/commits/owner questions, a stream
  file only for its Progress lines, archive only with grep.
- Load `references/*.md` only when the situation matches (list below), not by default.
- Use `progress <ID> "<text>"` for Progress lines instead of read-modify-write edits of the stream file.

## Several agents at once (avoid conflicts and lost edits)

Other sessions, subagents, Claude Code or Codex may be working in the same project right now. Claims are
advisory, live in `handoff/.claims.json` (git-ignored) and expire (default 180 min), so a dead session never
blocks for long. Exit code 3 = another agent holds it: nothing was written.
- `start --stream <ID>` marks you present and claims that stream; if it WARNs that someone holds it, pick other
  work or ask the owner. `new` claims the stream it creates. The brief lists other agents and what they hold.
- Before editing shared files (LIVE.md, RULES.md, QUESTIONS.md, plans, code another stream may touch):
  `claim <file|glob|dir/> --note "<why>"`, edit, `release <same>`. Quick check only: `can-edit <paths>`.
- Long work: `heartbeat` every hour or two. Wrap-up: `release` (all yours).
- Never `write_file` a whole shared file someone else may change; use `patch` or the script commands. If a write is
  refused as stale, re-read and merge; never overwrite (another agent's edit is in there).
- `claim --force` only when the holder is clearly gone (old `since`, owner says so); it is logged.
- Name: `--who`, else `HANDOFF_AGENT`, else `hermes-<session>`. Give each subagent its own `HANDOFF_AGENT`.

## Commands (project root; `handoff/handoff.py` once it exists)

```
start [--stream ID]               # session start (above)
brief [--stream ID]               # the short view again / another stream
new <ID> "<title>"                # new stream; do it as soon as new work starts
log "[<ID> <who>] <text>"         # timeline line (locked append; time from the clock)
render  /  check                  # rebuild HANDOFF.md / must print "fresh"
stats                             # size per part, trim hints
progress <ID> "<text>" [--status S]   # locked Progress append + updated:
claim <T>... [--note N] [--force]  release [T]  heartbeat  claims  can-edit <paths>
scan  migrate [--src FILE]  upgrade  version
HANDOFF_ROOT=<project> python3 <skill>/scripts/handoff.py init     # new project
```

## During work and wrap-up (core)

- Each real step: `progress <ID> "<text>"` (adds the line with the clock time and bumps `updated:`).
- Important events (deployed, rolled back, owner decision): `log`.
- Only the session that changes what runs edits `LIVE.md`, and only its own part. One writer per stream file;
  subagents report back, the owner session writes.
- Wrap-up: update the stream (Progress, `updated:`, `status:` in-progress|blocked|done); START HERE must stand alone
  (resume prompt, State, next steps in order with preconditions, open owner decisions, unchecked items, temporary
  cleanup) and stay <= 60 lines: move finished phase results under `## Progress` or a `### ... (done; reference)`
  heading (the brief skips those). Then `LIVE.md` if changed, `log`, `render`, `check` = fresh. If `check` notes the
  size, run `stats` and trim the biggest part.
- Commit explicit paths only (`handoff/`, `HANDOFF.md`), and only where the project's RULES/.gitignore track them.

## References (load on demand)

- `references/session-flow.md`: detailed start checks (plans newer than START HERE, "is there a plan I haven't run",
  go phrases), terse owner replies ("1 go", "merged", "checks ok"), owner-gated plans, handing results to another
  session, "do all you can do", init and migration.
- `references/owner-questions.md`: going through `QUESTIONS.md`, recording answers, one-by-one questions.
- `references/pitfalls.md`: scripted edits of QUESTIONS/streams/plans, git history rewrites, untracked state.
- `references/script-maintenance.md`: changing `handoff.py` itself (rehearsal, version bump, lock pitfalls).

## Key pitfalls

- Never hand-edit `HANDOFF.md`; render/check refuse. Move the text into `handoff/`, `render --force`.
- Stream status must be `in-progress`, `blocked` or `done`, or render fails.
- Write `log.md` only via `log`. Never put secrets in handoff files; point to where they live.
- A question put to the owner stays untouched until he answers it, even a trivial cleanup.
- Upgrading the project copy changes a tracked `handoff/handoff.py` in git projects: mention it, don't commit it
  unasked.
- After migrating a legacy handoff, grep memory, skills and the project's agent docs for the old path (e.g.
  `.ai/HANDOFF.md`) and repoint them to `HANDOFF.md` + `handoff/`; stale pointers send the next session to the stub.
- "What happened to the X you built" with no match on disk: search past sessions (`session_search`) and the
  filesystem before answering, then report what exists under its real name and what's missing; the owner's word for
  it ("plugin") may not be what was built.

## Verification

- `python3 handoff/handoff.py check` prints `fresh`.
- Script changes: follow `references/script-maintenance.md` (scratch copy, tests, rehearsal on copies of real
  projects, bump `VERSION`, `cd scripts && python3 -m unittest test_handoff`, 21 tests). Projects pick up the new
  version on their next run; no manual copying.
