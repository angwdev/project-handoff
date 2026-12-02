# project-handoff

A skill for AI coding agents (Hermes Agent, Claude Code, Codex and others that read `SKILL.md` skills) that
keeps a project's work state in plain files, so the next session, or an agent running at the same time,
continues exactly where the last one stopped.

```
<project>/
  HANDOFF.md            generated one-page view (never edited by hand)
  handoff/
    LIVE.md             what runs now (versions, rollback, data state)
    RULES.md            the owner's standing rules and conventions
    streams/<ID>.md     one file per piece of work: status, START HERE, Progress
    log.md              append-only timeline
    archive/            older handoff text, verbatim
    handoff.py          the script (upgrades itself from the installed skill)
```

## What it does

- **One command at session start.** `handoff.py start` finds the project, upgrades the project's copy of the
  script, converts an old hand-written `HANDOFF.md` or `.ai/HANDOFF.md`, re-renders if stale and prints a short
  brief (a fraction of the full page) so the agent spends few tokens getting oriented.
- **Creates a handoff when there is none.** In a project without one, `start` scans it (git state, stack,
  README, agent rule files, plans) and creates the handoff with a to-do for the agent. It refuses `$HOME`, `/`
  and folders that don't look like projects.
- **Several agents at once.** Agents claim the streams, files or folders they edit (`claim`, `release`,
  `heartbeat`, `claims`, `can-edit`). Claims are advisory, expire, and a conflicting claim exits with code 3
  without writing. `progress` and `log` write under a file lock, so parallel writers never lose lines.
- **Auto-upgrade.** Each project's `handoff/handoff.py` compares its `VERSION` with the installed skill's and
  replaces itself when the skill is newer (never downgrades). `HANDOFF_NO_UPGRADE=1` turns that off.
- **Guards.** `HANDOFF.md` is generated; `render` and `check` refuse to overwrite hand edits. Stream status is
  validated.

Python 3.10+ standard library only. Linux and macOS (uses `fcntl`).

## Install

Hermes Agent:

```
git clone https://github.com/angwdev/project-handoff
mkdir -p ~/.hermes/skills/productivity
cp -r project-handoff/skill ~/.hermes/skills/productivity/project-handoff
```

Claude Code (or any agent that reads `~/.claude/skills` / `~/.agents/skills`):

```
cp -r project-handoff/skill ~/.claude/skills/project-handoff
```

The project copies find the installed skill in those three places; anywhere else, set
`HANDOFF_SKILL_SCRIPT=/path/to/skill/scripts/handoff.py`. To update, copy the new `skill/` over the old one;
every project upgrades itself on its next run.

## Use

```
python3 ~/.hermes/skills/productivity/project-handoff/scripts/handoff.py start   # from inside a project
python3 handoff/handoff.py new API "Public API v2"
python3 handoff/handoff.py claim API src/api/ --note "routes refactor"
python3 handoff/handoff.py progress API "routes split into 3 modules, tests green"
python3 handoff/handoff.py log "[API alice] deployed v2.1 to staging"
python3 handoff/handoff.py release && python3 handoff/handoff.py render && python3 handoff/handoff.py check
```

The full guide for people is [`skill/scripts/README.md`](skill/scripts/README.md) (it is also copied into each
project). The agent instructions are [`skill/SKILL.md`](skill/SKILL.md) plus `skill/references/`, loaded only
when needed.

## Environment

| Variable | Meaning |
| --- | --- |
| `HANDOFF_ROOT` | project root (default: found by walking up from the current folder) |
| `HANDOFF_AGENT` | this agent's name for claims (default: Hermes session id) |
| `HANDOFF_CLAIM_TTL` | claim lifetime in minutes (default 180) |
| `HANDOFF_NO_UPGRADE` | `1` stops project copies from upgrading themselves |
| `HANDOFF_SKILL_SCRIPT` | path of the installed skill's `handoff.py` |
| `HANDOFF_PROJECT` | project name in the header (default: folder name) |
| `HANDOFF_LOG_TAIL` | log lines shown in `HANDOFF.md` (default 15) |

## Develop

```
cd skill/scripts && python3 -m unittest test_handoff
```

Bump `VERSION` in `skill/scripts/handoff.py` for every behaviour change, or installed projects never receive
it. `tools/export.py` refreshes `skill/` from a locally installed copy and strips private details.

## License

MIT
