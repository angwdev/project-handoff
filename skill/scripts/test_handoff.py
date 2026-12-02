import os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "handoff.py"
BASE_ENV = {**os.environ, "HANDOFF_NO_UPGRADE": "1"}
BASE_ENV.pop("HANDOFF_ROOT", None)
BASE_ENV.pop("HANDOFF_UPGRADED", None)
for _k in ("HANDOFF_AGENT", "HERMES_SESSION_ID", "CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "CODEX_SESSION_ID"):
    BASE_ENV.pop(_k, None)


def run(root, *args, ok=True, script=SCRIPT, env=None, cwd=None):
    e = {**BASE_ENV, **({"HANDOFF_ROOT": str(root)} if root else {}), **(env or {})}
    r = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, env=e, cwd=cwd)
    if ok:
        assert r.returncode == 0, r.stderr + r.stdout
    return r


def bump(src, dst_dir, version):
    """Copy the script (+ README) to dst_dir with a different VERSION: a fake newer skill copy."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    t = re.sub(r'^VERSION = ".*"$', f'VERSION = "{version}"', src.read_text(), count=1, flags=re.M)
    (dst_dir / "handoff.py").write_text(t)
    shutil.copy2(src.parent / "README.md", dst_dir / "README.md")
    return dst_dir / "handoff.py"


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proj"
        hd = self.root / "handoff"
        (hd / "streams").mkdir(parents=True)
        (hd / "LIVE.md").write_text("dashboard v27-abc live\n")
        (hd / "RULES.md").write_text("- stay in scope\n")
        (hd / "streams" / "27.md").write_text(
            "# 27: round\nstatus: in-progress\nupdated: 2026-11-03 09:00\n\n## START HERE\nread this\n\n"
            "### Phase A results (done; reference)\nold result line\n\n### Next\ndo B\n\n## Progress\nx\n")
        (hd / "streams" / "26.md").write_text("# 26: old\nstatus: done\n\n## START HERE\nold\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_log_appends_timestamped_line(self):
        run(self.root, "log", "[27 main] merged card A")
        run(self.root, "log", "[27 main] shipped")
        lines = (self.root / "handoff" / "log.md").read_text().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertRegex(lines[0], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} \[27 main\] merged card A$")

    def test_render_shows_live_and_active_streams_only(self):
        run(self.root, "render")
        out = (self.root / "HANDOFF.md").read_text()
        self.assertIn("GENERATED", out.splitlines()[0])
        self.assertIn("dashboard v27-abc live", out)
        self.assertIn("### 27: round (handoff/streams/27.md; status in-progress; updated 2026-11-03 09:00)", out)
        self.assertIn("read this", out)
        self.assertNotIn("\nold\n", out)
        self.assertIn("Done streams (1, newest first): 26: old (streams/26.md)", out)
        self.assertNotIn("## Progress", out)
        self.assertIn("- stay in scope", out)

    def test_check_detects_stale_and_hand_edits(self):
        run(self.root, "render")
        self.assertEqual(run(self.root, "check").stdout.strip(), "fresh")
        (self.root / "handoff" / "LIVE.md").write_text("changed\n")
        self.assertIn("STALE", run(self.root, "check", ok=False).stderr)
        run(self.root, "render")
        run(self.root, "check")
        with open(self.root / "HANDOFF.md", "a") as f:
            f.write("hand edit\n")
        self.assertIn("edited by hand", run(self.root, "check", ok=False).stderr)
        self.assertIn("edited by hand", run(self.root, "render", ok=False).stderr)
        run(self.root, "render", "--force")
        self.assertEqual(run(self.root, "check").stdout.strip(), "fresh")

    def test_bad_status_rejected(self):
        (self.root / "handoff" / "streams" / "bad.md").write_text("# bad\nstatus: wip\n")
        self.assertIn("status must be", run(self.root, "render", ok=False).stderr)

    def test_header_uses_project_name(self):
        run(self.root, "render")
        first = (self.root / "HANDOFF.md").read_text().splitlines()[0]
        self.assertTrue(first.startswith("# proj HANDOFF (GENERATED"), first)

    def test_init_sets_up_empty_project(self):
        proj = Path(self.tmp.name) / "acme"
        proj.mkdir()
        run(proj, "init")
        hd = proj / "handoff"
        for name in ("handoff.py", "README.md", "LIVE.md", "RULES.md", "log.md"):
            self.assertTrue((hd / name).exists(), name)
        self.assertTrue((hd / "streams").is_dir() and (hd / "archive").is_dir())
        self.assertEqual(run(proj, "check").stdout.strip(), "fresh")
        (hd / "RULES.md").write_text("- keep me\n")
        run(proj, "init")
        self.assertEqual((hd / "RULES.md").read_text(), "- keep me\n")

    def test_new_creates_stream_skeleton(self):
        run(self.root, "new", "28", "next round")
        t = (self.root / "handoff" / "streams" / "28.md").read_text()
        self.assertTrue(t.startswith("# 28: next round\nstatus: in-progress\n"))
        self.assertIn("## START HERE", t)

    def test_brief_is_short_and_skips_reference_parts(self):
        run(self.root, "render")
        out = run(self.root, "brief").stdout
        self.assertIn("## Focus: 27: round", out)
        self.assertIn("read this", out)
        self.assertIn("do B", out)
        self.assertNotIn("old result line", out)
        self.assertIn('skipped reference part "Phase A results (done; reference)"', out)
        self.assertIn("- stay in scope", out)
        self.assertIn("(1 done streams", out)
        self.assertIn("## Focus: 26: old", run(self.root, "brief", "--stream", "26").stdout)
        self.assertIn("no stream", run(self.root, "brief", "--stream", "zz", ok=False).stderr)

    def test_brief_shows_open_questions_line(self):
        (self.root / "handoff" / "QUESTIONS.md").write_text(
            "# Questions\nrule: drop its id from the \"Open on\" line\n\nOpen on 2026-11-19: Q3\n")
        self.assertIn("(handoff/QUESTIONS.md): Open on 2026-11-19: Q3", run(self.root, "brief").stdout)

    def test_stats_flags_reference_parts(self):
        run(self.root, "render")
        self.assertIn("done/reference parts", run(self.root, "stats").stdout)

    def test_project_copy_self_upgrades_and_rerenders(self):
        run(self.root, "init")  # copies the script into handoff/
        proj_script = self.root / "handoff" / "handoff.py"
        skill = bump(SCRIPT, Path(self.tmp.name) / "skill", "99.0.0")
        env = {"HANDOFF_NO_UPGRADE": "", "HANDOFF_SKILL_SCRIPT": str(skill)}
        r = run(None, "check", script=proj_script, env=env)
        self.assertIn("upgraded", r.stderr)
        self.assertEqual(r.stdout.strip(), "fresh")
        self.assertIn('VERSION = "99.0.0"', proj_script.read_text())
        r = run(None, "check", script=proj_script, env=env)  # same version now: no second upgrade
        self.assertNotIn("upgraded", r.stderr)
        older = bump(SCRIPT, Path(self.tmp.name) / "old", "0.0.1")  # never downgrade
        run(None, "check", script=proj_script, env={**env, "HANDOFF_SKILL_SCRIPT": str(older)})
        self.assertIn('VERSION = "99.0.0"', proj_script.read_text())

    def test_unversioned_project_copy_upgraded_by_start(self):
        run(self.root, "init")
        proj_script = self.root / "handoff" / "handoff.py"
        proj_script.write_text(re.sub(r'^VERSION = ".*"\n', "", proj_script.read_text(), flags=re.M))
        skill = bump(SCRIPT, Path(self.tmp.name) / "skill", "99.0.0")
        r = run(None, "start", script=skill, cwd=self.root / "handoff" / "streams",  # root found by walking up
                env={"HANDOFF_SKILL_SCRIPT": str(skill)})
        self.assertIn("unversioned -> 99.0.0", r.stderr)
        self.assertIn("## Focus: 27: round", r.stdout)

    def test_start_migrates_legacy_root_handoff(self):
        proj = Path(self.tmp.name) / "legacy"
        proj.mkdir()
        old = "# Handoff (2026-11-21)\n\n## Where things stand\nserver v3 runs\n\n## Next\n1. ship v4\n"
        (proj / "HANDOFF.md").write_text(old)
        r = run(proj, "start")
        self.assertIn("MIGRATED", r.stdout)
        arch = list((proj / "handoff" / "archive").glob("HANDOFF-legacy-*.md"))
        self.assertEqual(len(arch), 1)
        self.assertEqual(arch[0].read_text(), old)
        main = (proj / "handoff" / "streams" / "MAIN.md").read_text()
        self.assertIn("MIGRATION TODO", main)
        self.assertIn("#### Where things stand", main)
        self.assertTrue((proj / "handoff" / "handoff.py").exists())
        self.assertEqual(run(proj, "check").stdout.strip(), "fresh")
        self.assertNotIn("MIGRATED", run(proj, "start").stdout)  # second start: nothing left to migrate

    def test_migrate_dot_ai_leaves_pointer(self):
        proj = Path(self.tmp.name) / "tv"
        (proj / ".ai").mkdir(parents=True)
        (proj / ".ai" / "HANDOFF.md").write_text("# old ai handoff\nstate\n")
        run(proj, "migrate")
        self.assertTrue((proj / ".ai" / "HANDOFF.md").read_text().startswith("# Moved to HANDOFF.md"))
        self.assertTrue(list((proj / "handoff" / "archive").glob("ai-HANDOFF-legacy-*.md")))
        self.assertEqual(run(proj, "check").stdout.strip(), "fresh")
        self.assertIn("nothing to migrate", run(proj, "migrate").stdout)

    def test_start_in_non_project_does_nothing(self):
        proj = Path(self.tmp.name) / "empty"
        proj.mkdir()
        self.assertIn("doesn't look like a project", run(proj, "start").stdout)
        self.assertEqual(list(proj.iterdir()), [])
        (proj / "README.md").write_text("# x\n")
        self.assertIn("--no-create", run(proj, "start", "--no-create").stdout)
        self.assertFalse((proj / "handoff").exists())

    def test_start_creates_handoff_from_scan(self):
        proj = Path(self.tmp.name) / "newproj"
        (proj / "src").mkdir(parents=True)
        (proj / "README.md").write_text("# New Proj\n\nA tool that does things.\n")
        (proj / "AGENTS.md").write_text("- be careful\n")
        (proj / "package.json").write_text('{"name": "np", "scripts": {"build": "x", "test": "y"}}')
        (proj / ".env").write_text("SECRET=topsecret\n")
        g = lambda *a: subprocess.run(["git", "-C", str(proj), *a], capture_output=True, check=True)
        g("init", "-q")
        g("remote", "add", "origin", "https://user:tok@example.com/r.git")
        r = run(None, "start", cwd=proj / "src", env={"HANDOFF_SKILL_SCRIPT": str(SCRIPT)})  # git top level wins
        self.assertIn("CREATED a handoff", r.stdout)
        main = (proj / "handoff" / "streams" / "MAIN.md").read_text()
        for want in ("SCAN TODO", "package.json np (scripts: build, test)", "README: New Proj | A tool that does things.",
                     "AGENTS.md", "https://example.com/r.git", ".env present"):
            self.assertIn(want, main)
        self.assertNotIn("topsecret", main + r.stdout)
        self.assertNotIn("tok@", main)
        self.assertIn("- AGENTS.md", (proj / "handoff" / "RULES.md").read_text())
        self.assertEqual(run(proj, "check").stdout.strip(), "fresh")
        self.assertNotIn("CREATED", run(proj, "start").stdout)

    def test_claims_block_other_agents(self):
        a, b = {"HANDOFF_AGENT": "alice"}, {"HANDOFF_AGENT": "bob"}
        run(self.root, "claim", "27", "src/api/", env=a)
        (self.root / "src" / "api").mkdir(parents=True)
        r = run(self.root, "claim", "27", env=b, ok=False)
        self.assertEqual(r.returncode, 3)
        self.assertIn("alice", r.stderr)
        self.assertEqual(run(self.root, "can-edit", "src/api/x.py", env=b, ok=False).returncode, 3)
        self.assertEqual(run(self.root, "can-edit", "src/*", env=b, ok=False).returncode, 3)  # glob over a held dir
        run(self.root, "can-edit", "src/web/x.py", env=b)
        run(self.root, "can-edit", "src/api/x.py", env=a)  # own claim is fine
        self.assertEqual(run(self.root, "progress", "27", "bob step", env=b, ok=False).returncode, 3)
        self.assertNotIn("bob step", (self.root / "handoff" / "streams" / "27.md").read_text())
        brief = run(self.root, "brief", env=b).stdout
        self.assertIn("Other agents active here now", brief)
        self.assertIn("alice: handoff/streams/27.md", brief)
        run(self.root, "release", env=a)
        run(self.root, "claim", "27", env=b)
        self.assertEqual((self.root / "handoff" / ".gitignore").read_text().splitlines()[0], ".claims.json")

    def test_force_takeover_and_expiry(self):
        run(self.root, "claim", "27", "--ttl", "0", env={"HANDOFF_AGENT": "gone"})  # expires at once
        run(self.root, "claim", "27", env={"HANDOFF_AGENT": "bob"})
        r = run(self.root, "claim", "27", "--force", env={"HANDOFF_AGENT": "carol"})
        self.assertIn("carol holds", r.stdout)
        self.assertIn("took over handoff/streams/27.md from bob", (self.root / "handoff" / "log.md").read_text())

    def test_progress_appends_and_bumps_updated(self):
        env = {"HANDOFF_AGENT": "alice"}
        run(self.root, "progress", "27", "did C", env=env)
        run(self.root, "progress", "27", "did D", "--status", "blocked", env=env)
        t = (self.root / "handoff" / "streams" / "27.md").read_text()
        self.assertRegex(t, r"## Progress\nx\n\d{4}-\d\d-\d\d \d\d:\d\d did C\n\d{4}-\d\d-\d\d \d\d:\d\d did D\n$")
        self.assertNotIn("updated: 2026-11-03 09:00", t)
        self.assertIn("status: blocked", t)
        self.assertIn("read this", t)

    def test_start_with_stream_claims_it_or_warns(self):
        run(self.root, "start", "--stream", "27", env={"HANDOFF_AGENT": "alice"})
        r = run(self.root, "start", "--stream", "27", env={"HANDOFF_AGENT": "bob"})
        self.assertIn("WARNING: stream 27 is held by another agent", r.stdout)
        self.assertIn("alice", r.stdout)

    def test_new_claims_for_its_agent(self):
        run(self.root, "new", "29", "x", env={"HANDOFF_AGENT": "alice"})
        self.assertEqual(run(self.root, "can-edit", "29", env={"HANDOFF_AGENT": "bob"}, ok=False).returncode, 3)


if __name__ == "__main__":
    unittest.main()
