# Session flow: detailed rules

Load this when a session start, a terse owner reply, an owner-gated plan, a handoff to another session or a wrap-up is more than routine. Commands assume the project root; `start`/`brief` replace reading the whole HANDOFF.md.

Start of a session:
1. Run `start` (SKILL.md "Session start"); it upgrades, migrates, renders if stale and prints the brief.
   Read the full `HANDOFF.md` only when the brief points you there.
2. Pick your stream from the brief's list (`brief --stream <ID>` for one that isn't in focus) and follow its
   START HERE. Open the stream file only when you need its Progress lines.
3. Check START HERE against the files before acting on it: `ls -la .hermes/plans/` (newest first)
   and the deliverables it names. A plan saved after the last render means the previous session wrote
   it but never updated the handoff, so START HERE is one step behind. Resume from that plan's first
   unexecuted task (its Task 1 baseline guard tells you), not from "write plan N".
   "start last plan" means execute the newest saved plan.
4. Asked to check the handoff or plan before starting: don't begin the next step. Confirm the newest
   plan was fully executed (its deliverables exist, files it removes are gone, the document carries its
   revision), re-run the tests START HERE lists and compare the counts, read the "Open on" line of
   `QUESTIONS.md`, and grep `handoff/` for text an older revision left behind. Report what is consistent
   and what is stale (ask before fixing stale lines), then put the one open owner question in chat.
   A short, misspelled follow-up ("check arquitecture and config") is a review request: state the
   reading in one line, review, and change nothing.
5. "Is there a plan I haven't run?": list `.hermes/plans/` newest first, read the tail of each plan's
   `## Execution state` (awk from that heading to the next `## `), and grep the streams/log for the plan's
   remaining step IDs ("F6 done", "phase H"). Answer in three groups: plans never started (usually none),
   plans partly run with their remaining steps and who each one waits on, and open stream items that are not
   plans. Flag stray files there (0-byte, odd names) as a question; don't touch them.
6. A bare go phrase that matches a START HERE item's quoted name ("cleanup go") authorizes that item, but the
   project's "written plan before host changes" rule still applies: survey read-only, write the plan, do the
   agent-only and additive steps (backups, branch + push), and stop at the first owner step (PR merge).
   Ship any already-merged work that is still waiting first, as its own step under its own stream, so the GO'd
   change ships alone. His "merged" then resumes the same plan to its end in that turn; record every task's result
   in the plan's Execution state, the stream item, LIVE.md and the project's infra doc before the reply.

During work:
- New piece of work: `new <ID> "<title>"` right away, then fill in START HERE.
- Each real step: add a Progress line to your own stream and bump `updated:`.
  Take times from `date` or the line `log` prints, never from memory.
- Important events (deployed, rolled back, owner decision): `log`.
- Only the session that changes what's running edits `LIVE.md`, and only its own part.
- Executing a saved plan: when a step's command proves wrong or an owner answer changes mid-run, fix that
  command and its Expected in the plan itself and note the deviation in the plan's Execution state, so the
  next session can rerun the plan as written; keep START HERE's resume prompt naming the next task number.
- A terse reply naming numbers ("go 8", "x is done now, go 8") answers the numbered "Open questions" of the
  newest plan in `.hermes/plans/` (see the stream's WAITING line): resolve it there instead of asking. At the
  START of a session (no numbered list in this chat yet), "1 go" means item 1 of the newest stream's START HERE
  "Open, in order" list (sort streams by `updated:`); do exactly that item, `log` the result, `render`. "3
  decisions what are they?" = explain that item's open questions: grep the stream for their IDs, then read the
  plan's "Open questions" section for the lettered options, and reply in plain text: per question what it
  protects and today's risk in one or two sentences, the options with the recommended one first, any value he must
  supply (an IP, a token), and the answer format ("5a 7a 8a"). A
  statement that he already did something ("the repo is under an organization now") answers the matching option and is
  a change made outside the plan: verify its knock-on effects read-only before executing dependent steps,
  record the answer in the plan's Execution state, and run the GO'd phase only up to the first owner step.
  "merged" for a PR: confirm `merged` via the API, then read the CI run it started (status AND the failing step's
  log) before the dependent step; a failed run gets its root cause and a proposed fix (owner OK) in the reply,
  recorded in START HERE first, never a silent retry.
- The owner reporting one of his listed hand checks ("<url> done", "checks ok", "d failed"): mark that letter DONE
  with the `date` stamp and his words inside the same START HERE item (keep the other letters' text), bump
  `updated:`, `log` as `[<ID> owner]`, `render`, `check`; reply with the checks still open and what you will verify
  after each (e.g. the rebuild log after a CMS publish). A check gated on an agent item ("a waits for #1") becomes
  askable as soon as that item is DONE: say so in the reply that closes it.
- A one-word owner answer to an item in a stream's "Ask the owner" NEXT line (no QUESTIONS.md entry):
  rewrite that item in the stream as "ANSWERED <stamp>: <concrete meaning>", append the same meaning at
  the END of the plan's Execution state, `log`, `render`, `check`; then ask the items still open in that line.
- Waiting on an owner step inside a GO'd phase: first check the host for whether he already did it (a
  secret file still 0 bytes = not done), then run that phase's agent-only steps that don't depend on it,
  record them in the plan's Execution state, and only then hand him his step in the same reply.
- An owner step that fails (he pastes an error): check the host state read-only first (did anything
  change?), then fix the script, `log` it, and give him the same command again.
- A command whose approval prompt timed out is NOT consent: run nothing further on that path. Record the
  paused state in START HERE (what is live now, pending triggers, test artifacts to delete, steps not done),
  `log`, `render`, then ask for that exact command in plain words: what it writes, and what it cannot touch.
  After his OK, run the same command unchanged.
- Handing results to another session's stream ("add to plan notes and handoff so the main session can pick
  it up"): (1) in YOUR stream add a section "For the <other> session" with what it must do differently, in
  its step order: the exact value to pin (tag + digest, superseding any earlier one), gotchas that break its
  steps, settings to copy, checks with expected results, pieces it must keep, and the open owner choices it
  must ask before a named step; set your stream `done` when nothing is left for you. (2) The owner's request
  authorizes small edits to the other session's plan, but only these: replace the placeholders or stale
  values your work settles (search the plan for them), pointing to your stream; add one dated note to that
  plan's Execution state, never rewrite its steps. (3) `log` a line addressed to that session, `render`,
  `check`. Tell the owner that the other session must re-read the plan before its next step.
- "continue with the plan" when every remaining step is owner-gated (his checks, a rollback window, a UI-only
  step, a decision): first do every agent-side bit that needs no OK (look up the exact UI fields in the current
  vendor docs, write them into START HERE), then send ONE numbered reply: his actions, the decisions with lettered
  options and the recommendation first, and "what I work on next" as lettered options naming what each one changes
  and needs, ending with the answer format ("1 done, 2a, 4a"). A reply like "4a go" authorizes exactly the item as
  described there (branch + PR, rehearsal), not the neighbouring items of the same plan phase; keep any DEV change it
  needs at merge time as a separate owner OK.
- "Is it live?" after publishing an artifact: answer from the plan's phases (published vs deployed vs
  cutover), name the step that first uses it and what still pins a stale value; don't infer from the
  publish alone.
- "what is left that you can do?": split the answer into agent-only items (writing plans, scratch-clone drafts,
  re-running prepared scripts; nothing changes on hosts or remotes), timed checks you can read later (with UTC
  times), and items needing him (numbered, with a recommendation). End with the answer format. "do all you can
  do" then authorizes ONLY the agent-only group. Owner-gated items stay asked, even cleanups of things already
  marked "delete now". Run the quick item yourself and give the independent heavy ones to parallel subagents
  (no more than 4). Each subagent gets: the skills to load, the read-only and never-print rules, and ONE new
  output path (a plan file or a drafts folder). Forbid it from editing `handoff/`, existing plans and the real
  repo checkout. Record your own item in your stream right away (`log`, `render`, `check`) and end the turn
  with a one-line status. When the results come back, review them, then write their Progress lines and owner
  questions into the streams yourself.

End of a session ("handoff", "wrap up", "save state"):
1. Update your stream: Progress, `updated:` and `status:` (`done` only when it is
   finished and checked). START HERE must work on its own: the next steps in
   order, each with its precondition, open owner decisions, what hasn't been
   checked, and temporary things to clean up.
   When a phase finishes, its step results pile up in the NEXT list and bury what comes next: move them under
   a "<phase> results (done; reference)" heading, then rewrite the top of START HERE as resume prompt (which
   skills, files and runbook to read, what NOT to rerun), a dated "State" paragraph (what runs where, what is
   public), what is prepared but not run, and "OWNER QUESTIONS OPEN". Refresh the temporary-cleanup list too:
   drop items already removed and add every backup/test file the phase left on each host.
2. Update `LIVE.md` if you changed what's running.
3. `log` the event, `render`, then `check` must print `fresh`.
4. If the project is a git repo, commit explicit paths only (`handoff/`, `HANDOFF.md`),
   and only with the owner's OK if that's the project's rule.

New project (`init`): run the init line above. It copies `handoff.py` + `README.md`
into `<project>/handoff/`, seeds LIVE/RULES/log, and renders. Existing files
are never overwritten. Then put the owner's standing rules in `RULES.md`, create
the first stream, render. Finally, add the project to "Known projects" above
(`skill_manage` patch).

Migrating a legacy handoff (hand-written `HANDOFF.md` or `.ai/HANDOFF.md`): `start` does it by itself, or run
`migrate [--src <file>]`. Then do the MIGRATION TODO in the new MAIN stream in the same session: read the archive copy
once, move what runs now to `LIVE.md`, standing rules to `RULES.md`, current work into START HERE (<= 60 lines),
separate work into more streams, delete the TODO paragraph, `log`, `render`, `check`. Delete what's left in `.ai/`
only if the owner asked for that. Don't commit unless the project's rules say so.
