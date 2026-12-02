# Changing handoff.py (the skill's script)

Load this before editing `scripts/handoff.py`, its tests or README.

## Procedure

1. Back up the skill dir (`cp -a <skill> $TMPDIR/project-handoff-backup-<date>`), then work on copies in a scratch
   dir (`$TMPDIR/ph-new/`: handoff.py, test_handoff.py, README.md). The file tools refuse to overwrite a file not
   fully read in this session; a scratch copy + `cp` back avoids loading 25 KB just to replace it.
2. Add or adjust a test for every behaviour change; run `/usr/bin/python3 -m unittest test_handoff` in the scratch
   dir. Tests set `HANDOFF_NO_UPGRADE=1` and fake a newer skill with `HANDOFF_SKILL_SCRIPT` + a bumped VERSION.
3. Rehearse on real data before installing: rsync copies of real projects into `$TMPDIR/ph-new/sim/<name>`
   (`HANDOFF.md handoff .ai .hermes`, excluding .git/worktrees), and run
   `HANDOFF_SKILL_SCRIPT=<scratch>/handoff.py python3 <scratch>/handoff.py start` in each. Cover one generated
   project with QUESTIONS.md and a big stream, one legacy root HANDOFF.md, one `.ai/HANDOFF.md`. Check: rc 0, `check` = fresh, brief size vs HANDOFF.md size, the "Open on" line is the real one.
4. Bump `VERSION`, copy the files into `scripts/`, re-run the tests there. Projects upgrade on their next run.
   Copies older than 2.0.0 have no self-upgrade: bootstrap them once with `python3 <skill>/scripts/handoff.py
   upgrade` from each project root, then `check` and the project's own tests.
5. Report which tracked files changed in git projects (`git status -s handoff HANDOFF.md`); don't commit.

## Pitfalls

- `locked()` uses `flock` on a fresh fd: a nested `locked()` in the same process deadlocks (flock is per open file
  description). Never wrap a command that calls `cmd_render`/`cmd_init` in `locked()`.
- `start` must stay short: silence the stdout of nested init/render/migrate calls; print one MIGRATED line instead.
- Changing render output makes every project's `check` STALE until re-rendered; `upgrade_project` re-renders only
  when HANDOFF.md was not hand-edited, so keep that order (measure cleanliness before copying the new script).
- Match QUESTIONS.md's "Open on" with `^[\W_]*Open on`: the file's header rules mention "Open on" mid-line.
- Keep `find_root` stopping at `$HOME`: a stray `~/HANDOFF.md` must never become a project root.
- `start` creates a handoff from a scan when none is found, and `scripts/` itself has a README (a project marker):
  tests must point `HANDOFF_ROOT` or `cwd` at a temp project, and `create_root` must keep refusing the Hermes skills
  dir and `$HOME`. After test runs, `ls scripts/` must show only the 3 files (delete stray `handoff/`, `HANDOFF.md`,
  `__pycache__`).
- Claims and `progress` read-modify-write inside one `locked()` call; check conflicts and write in the same call, or
  two agents can both pass the check. Stress it: 30 parallel `progress` calls must leave 30 lines.
- Relative claim paths resolve against cwd only when cwd is inside the project, else against the root; a plain path
  claim also holds everything below it, so `src/api/` and `src/api/x.py` conflict.
- Every behaviour change needs a VERSION bump, or projects already on the current number never receive it.
