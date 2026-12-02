# Pitfalls (full list)

Load this before scripted edits of QUESTIONS.md, streams or plans, and before git history work.

- Anything you put to the owner as a question stays untouched until he answers it, even a trivial cleanup (an
  empty stray file): his next reply may answer a different item, and acting anyway breaks the scope rule.
- Patch `QUESTIONS.md` with an anchor that occurs once. Answered-section lines share endings
  like "(Interpretation of the free-form answer.)" and "(decision NN).", so the fuzzy `patch`
  matcher may insert mid-line and move the next line's tail. Anchor on the previous entry's
  unique text, end `old_string` with the line's trailing `\n` so the match ends on a line
  boundary, then re-read the end of the file. With many answers to record, a small
  `execute_code` helper is more reliable than `patch`: it does an exact string edit of the
  "Open on" line, inserts the `Answer:` line before the next `\n#` after the question's
  `### <ID>` heading, and appends the meaning line at the end of the file. Define it once;
  the kernel keeps it between calls. Have the helper take its stamp from `date '+%Y-%m-%d %H:%M'`
  itself (subprocess) rather than a typed argument: typed times drift ahead of the clock across a
  long Q&A, and later stream and log lines then disagree with `log.md`. Its "Open on" edit must handle the ID being last before a
  parenthesis ("OLD (D9..."), or it leaves "GO, (" or a stray ID; print the line after each edit.
- Handoff asked right after a plan was saved and before its first task ran: create the stream now (state =
  "written, not executed", the owner's answers so far, the go words per phase). If a task of that plan creates
  the same stream with `handoff.py new`, it would now fail (`new` exits on an existing file): change that task
  to rewrite START HERE between the `## START HERE` and `## Progress` headings, rehearse it again, and note the
  change in the plan's Execution state.
- When the owner asks for a handoff after the questions, the stream's START HERE is the deliverable: list
  every answer as a concrete delta to the plan (which sections and tasks change), so the next session can
  write the next revision without rereading the chat.
- When an edit script both replaces text and slices a section by index, compute the indices after the replacements (or slice first): stale indices silently cut the middle of START HERE. Re-read the stream after every scripted edit.
- Plans in `.hermes/plans/` get many scripted Execution-state appends; one bad edit can cut the file down to its log
  and the loss goes unnoticed until the next phase. New Execution-state notes go at the END of that section (just
  before the next `## ` heading): anchoring a `patch` on a familiar older line drops the note mid-history, where the
  next session doesn't look. Before executing a phase, `grep -n '^## ' <plan>` and confirm
  that phase's section exists; after each scripted plan edit, check the `## ` count is unchanged. To recover, look
  for full copies (plan-rehearsal workspaces under the scratch dir, e.g. `*/wsim/.hermes/plans/`, and archived tool
  output under `~/.hermes/cache/pruned/`), splice the newest body under the current log, keep the damaged file
  beside the migration files, and note the restore in Execution state.
- Never edit `HANDOFF.md` by hand: render/check detect it (a hash in
  `.last-render.sha256`) and refuse. Move the text into `handoff/` and
  `render --force`.
- Stream status must be `in-progress`, `blocked` or `done`, or render fails.
- Write `log.md` only through `handoff.py log` (it locks the file and appends
  whole lines, so parallel sessions never mix lines).
- One writer per stream file. Subagents report back; the owning session writes.
- `archive/` can be huge: grep it, never load it whole.
- Never put secrets in handoff files; point to where they live instead.
- The header uses the project folder name; set `HANDOFF_PROJECT` to override.
- Before staging handoff files, read the project's `handoff/RULES.md` and `.gitignore`: some projects keep
  the handoff state untracked (e.g. only `handoff.py` and its tests are in git), and there the
  handoff is saved with `render` and `check`, never with a commit.
- Taking tracked state files out of git history without losing them on disk: rewrite in a scratch clone
  (`git clone --no-local`, `git filter-branch --prune-empty --index-filter 'git rm -r -q --cached
  --ignore-unmatch <paths>'`), verify there, then in the real repo create a backup branch, `git fetch
  <clone> main:rewritten`, `git reset --soft rewritten`, `git rm -r --cached <paths>`. Running filter-branch
  in the real repo deletes the files from the working tree. Only with the owner's explicit OK.
