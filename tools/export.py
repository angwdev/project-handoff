#!/usr/bin/env python3
"""Copy the installed project-handoff skill into this repo, with private details removed.

Usage: python3 tools/export.py [--src ~/.hermes/skills/productivity/project-handoff]

The installed skill keeps a "Known projects" list and examples that name private projects and paths.
This script strips/generalises them, then fails if any private marker is still present, so nothing
private reaches the public repo. Run it, review `git diff`, run the tests, commit.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FILES = ["SKILL.md", "scripts/handoff.py", "scripts/test_handoff.py", "scripts/README.md",
         "references/session-flow.md", "references/owner-questions.md", "references/pitfalls.md",
         "references/script-maintenance.md"]

# (regex, replacement) applied to every file, in order
RULES = [
    (r"\nKnown projects:\n(?:- .*\n(?:  .*\n)*)+", ""),  # private project list in SKILL.md
    (r"author: Angelo, Hermes Agent", "author: angwdev, Hermes Agent"),
    (r"\(agent-records: only `handoff.py` and its tests are in git\)",
     "(e.g. only `handoff.py` and its tests are in git)"),
    (r'\("sdc is an organization now"\)', '("the repo is under an organization now")'),
    (r"Cover one generated\n   project with QUESTIONS.md and a big stream \(SDC\), one legacy root HANDOFF.md \(MMCP\), "
     r"one `.ai/HANDOFF.md`\n   \(teinvitoa\)\.",
     "Cover one generated\n   project with QUESTIONS.md and a big stream, one legacy root HANDOFF.md, one "
     "`.ai/HANDOFF.md`."),
    (r"\d+\. Public repo: .*\n(?:   .*\n)*", ""),  # maintainer-only publishing step (local path, identity)
]
PRIVATE = re.compile(r"Angelo|\bSDC\b|sdcsecurity|teinvitoa|digitalissues|animationmagazine|\bMMCP\b|"
                     r"agent-records|joypad|/home/angelo|Documents/(Work|ANGW)|sdc-astro|BizHawk|melonDS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(Path.home() / ".hermes/skills/productivity/project-handoff"))
    src = Path(ap.parse_args().src).expanduser()
    leaks = []
    for rel in FILES:
        text = (src / rel).read_text()
        for rx, rep in RULES:
            text = re.sub(rx, rep, text)
        for n, line in enumerate(text.splitlines(), 1):
            if PRIVATE.search(line):
                leaks.append(f"{rel}:{n}: {line.strip()[:120]}")
        dst = REPO / "skill" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text)
        shutil.copymode(src / rel, dst)
    if leaks:
        print("PRIVATE details left (add a rule in tools/export.py, re-run):\n" + "\n".join(leaks), file=sys.stderr)
        sys.exit(1)
    print(f"exported {len(FILES)} files from {src} to {REPO / 'skill'}; review `git diff`, then run the tests")


if __name__ == "__main__":
    main()
