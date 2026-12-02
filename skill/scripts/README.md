# How the handoff works

The handoff is how one work session passes its state to the next one, so nothing depends on
memory or chat history. It has two parts:

- `handoff/` : the source files. These are the only files anyone edits.
- `HANDOFF.md` : one generated file that joins the source files into a single page to read at
  the start of a session. Nobody edits it by hand.

## Why it is split up

A single big file breaks when several sessions work at the same time: two of them edit the same
file, and one overwrites the other's changes. Splitting it means each piece has one writer, and
the shared timeline only ever gets lines appended to it, so parallel sessions don't overwrite
each other.

## The files in handoff/

LIVE.md
  What is running right now: current versions, how to roll each one back, the state of the
  data, anything temporary that is still around. Only the session that actually changes the
  running system edits it. Edit only your own part, never rewrite the whole file.

RULES.md
  Standing rules and conventions, the tools in use, where things are in the code, long-term
  open items. Rarely changes.

streams/<ID>.md
  One file per piece of work (a "stream"). It starts with three header lines:

      status: in-progress | blocked | done
      owner: <who owns it>
      updated: <YYYY-MM-DD HH:MM>

  and has two sections:

      ## START HERE   what the next session needs: a ready-to-paste prompt to resume,
                      which skills/docs to load, where the state is, decisions already
                      made, questions to ask before building, pointers into the code.
      ## Progress     dated lines, one per step done.

  Exactly one session owns and edits a stream file. Helpers working for that session don't
  write to it; they report back and the owner writes.

log.md
  Append-only timeline, one timestamped line per event (merged, deployed, rolled back,
  decision taken). Any session may add a line, but only through the script (see below), never
  by editing the file.

archive/
  Old handoff text kept word for word. Search it with grep for a date, name or version; don't
  load it whole.

.lock, .last-render.sha256
  Internal files used by the script. Don't touch them.

## What HANDOFF.md contains

`render` builds it in this order:

1. A short "how to use" note.
2. LIVE: the whole of LIVE.md.
3. Active streams: for every stream whose status is not `done`, its title, file, status,
   last update, and its START HERE section. The Progress section is left out on purpose to
   keep the page short; open the stream file to see it.
4. A single line naming the done streams (count + the newest 5).
5. The last 15 lines of log.md (HANDOFF_LOG_TAIL changes it).
6. RULES: the whole of RULES.md.
7. A pointer to archive/.

So a new session reads one page and knows what is running, what is in progress, what just
happened, and the rules.

## The script: handoff/handoff.py

Run from the folder that contains `handoff/` (or any folder below it: the script walks up to find it).

    python3 handoff/handoff.py start [--stream <ID>]
        The one command to run at the start of a session. It upgrades handoff.py from the
        project-handoff skill if the skill has a newer version, turns an old hand-written
        HANDOFF.md (or .ai/HANDOFF.md) into this layout (see "Old handoffs"), re-renders if
        HANDOFF.md is stale, and prints the brief view below.

    python3 handoff/handoff.py brief [--stream <ID>]
        A short view for agents, a fraction of HANDOFF.md: the first 15 lines of LIVE.md, the
        list of active streams, the START HERE of one stream (the newest, or --stream), the
        "Open on" line of QUESTIONS.md, the last 8 log lines and RULES.md (or a pointer when it
        is long). Subsections of START HERE whose heading says "(done" or "reference" are
        left out with a pointer. It also names plans in .hermes/plans/ saved after the stream
        was last edited.

    python3 handoff/handoff.py stats
        Size of each part of HANDOFF.md, biggest first, with hints (START HERE over 60 lines,
        done/reference parts that belong under Progress). `check` prints a note when
        HANDOFF.md is over 23 KB.

    python3 handoff/handoff.py upgrade | version
        Copy a newer handoff.py (and README.md, and test_handoff.py if the project has it) from
        the skill / show the versions. Normally not needed: every run of a project copy checks
        the skill's VERSION and upgrades itself first (atomic copy, then the same command runs
        again; HANDOFF.md is re-rendered if it was not hand-edited). It never downgrades.
        HANDOFF_NO_UPGRADE=1 turns this off; HANDOFF_SKILL_SCRIPT points at another skill copy.

    python3 handoff/handoff.py migrate [--src <file>]
        Turns an old hand-written handoff into this layout (`start` does it by itself).

    python3 handoff/handoff.py init
        Sets up handoff/ (streams/, archive/, LIVE.md, RULES.md, log.md) and renders the
        first HANDOFF.md. Run it from the skill copy with HANDOFF_ROOT=<project folder>; it
        copies itself and this README into the project. Existing files are left alone.

    python3 handoff/handoff.py new <ID> "<title>"
        Creates streams/<ID>.md with the header lines and empty START HERE / Progress
        sections. Refuses if the file already exists.
        Option: --owner "<name>" (default "main thread").

    python3 handoff/handoff.py log "[<ID> <who>] <text>"
        Appends one line "<YYYY-MM-DD HH:MM> <text>" to log.md and prints it. It takes a lock
        and opens the file in append mode, so two sessions logging at once never mix up their
        lines.

    python3 handoff/handoff.py render
        Rebuilds HANDOFF.md from the source files. It refuses if HANDOFF.md was edited by hand
        since the last render: move that text into the right file in handoff/ and render
        again, or use `render --force` to throw the hand edit away.
        It stops with an error if a stream has a status other than in-progress, blocked
        or done.

    python3 handoff/handoff.py check
        Prints "fresh" if HANDOFF.md matches the source files. Exits with an error if it was
        edited by hand or if the source files changed since the last render.

How the hand-edit detection works: after each render the script saves a hash of HANDOFF.md
(without the first line, which holds the render time) in .last-render.sha256. If the file
no longer matches that hash, someone edited it by hand.

The header names the project after its folder; set HANDOFF_PROJECT to override.

## Several agents at once

Agents (Hermes sessions, subagents, Claude Code, Codex) can work in the same project at the same time. To keep
them from overwriting each other, each one says what it is editing:

    claim <stream ID | file | glob | dir/> ... [--ttl MIN] [--note TEXT]
        Records a claim in handoff/.claims.json (git-ignored). If another agent already holds an
        overlapping claim, nothing is written and the command exits with code 3, naming the holder.
        Claims expire after the TTL (default 180 minutes, HANDOFF_CLAIM_TTL), so a crashed session
        never blocks anyone for long. `--force` takes a claim over and logs it.
    release [targets]    drop your claims (all of them without targets)
    heartbeat            extend all your claims during long work
    claims               list everyone's live claims (yours marked *)
    can-edit <paths>     exit 3 if another agent holds any of them; run it before editing shared files
    progress <ID> "<text>" [--status S]
        Appends a Progress line and updates `updated:` inside the lock, so two agents adding lines
        at the same moment never lose one. Refuses (exit 3) while another agent holds the stream.

The agent name comes from --who, else HANDOFF_AGENT, else the Hermes session id. `start` records you as
present, `start --stream <ID>` also claims that stream (or warns that someone else holds it), `new`
claims the stream it creates, and `brief` lists the other agents working here and what they hold.

## No handoff yet

`start` in a folder without a handoff scans it and creates one: the project root is the git top level
(or the folder itself), and it must look like a project (git repo, README or a build file; never $HOME).
The scan (also `scan` on its own) lists the top-level files, git branch/remotes (credentials removed)/
recent commits/uncommitted count, the stack (package.json scripts, pyproject, go.mod, Gradle, compose,
CI workflows...), the README's title and first line, agent rule files (AGENTS.md, CLAUDE.md...),
docs and saved plans, other handoff-like notes, and whether a .env exists (its values are never read).
That goes into a MAIN stream with a SCAN TODO; rule files are listed in RULES.md as pointers.
`start --no-create` only reports.

## Old handoffs

A HANDOFF.md that was not generated by this script, or a .ai/HANDOFF.md, is converted on
`start` or `migrate`:

1. The old file is copied word for word to handoff/archive/<name>-legacy-<date>.md.
2. handoff/ is set up as with `init`. A root HANDOFF.md is replaced by the generated one;
   .ai/HANDOFF.md becomes a short "Moved to HANDOFF.md" note (the rest of .ai/ is untouched).
3. A stream MAIN gets a MIGRATION TODO and the first 40 lines of the old file. The session
   that ran the migration then splits the old text: what runs now into LIVE.md, standing
   rules into RULES.md, current work into START HERE (60 lines at most), separate work into
   more streams. Nothing is committed.

## Typical flows

Starting a session
  `start`, then follow your stream's START HERE.

Starting new work
  1. `new <ID> "<title>"` right away, so the stream exists even if the session dies early.
  2. Fill in START HERE as you learn things (decisions, open questions, pointers).
  3. `log` the start, `render`.

During the work
  - Add a Progress line for each real step and keep the `updated:` line current.
  - `log` the important events.
  - Take timestamps from the clock (the line `log` prints, or `date`), never from memory,
    so Progress and log.md stay in the same order.

Ending a session
  1. Update your stream: Progress, `updated:`, and `status:` (`done` only when finished and
     checked).
  2. Update LIVE.md only if you changed what is running, and only your part of it.
  3. `log` the event, `render`, then `check` must print "fresh".
  4. Commit with explicit paths (`handoff/`, `HANDOFF.md`, plus any files you meant to
     include), never "add everything", so unrelated drafts in the folder aren't swept in.

Handing work to a new session
  Create (or update) the stream, write a START HERE that stands on its own: the next steps in
  order, each with what has to be true before it ("only after X is checked"), decisions still
  to ask, what was not checked yet, and anything temporary to clean up at the end. Then log,
  render, commit and stop. The new session opens HANDOFF.md, finds the stream under
  "Active streams", and pastes its resume prompt.

Several sessions at once
  Each session owns its own stream file. Shared facts about what is running live in LIVE.md,
  written by whoever changed them. Everyone may `log`. Whoever renders last produces the
  combined page; render takes a lock, so two renders don't collide.

## Rules in short

- Never edit HANDOFF.md; edit handoff/ and run `render`.
- One writer per stream file; only the session that changes the running system edits LIVE.md.
- Write to log.md only through `handoff.py log`.
- Old material goes to archive/; search it, don't load it.
- Finish with `render` + `check` = fresh, and commit explicit paths.
