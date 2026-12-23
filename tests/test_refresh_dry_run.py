"""The CI dry run must replay the real refresh workflow and never publish."""
import importlib.util, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("refresh_dry_run", ROOT / "scripts/refresh_dry_run.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

import yaml


class RefreshDryRunTests(unittest.TestCase):
    def setUp(self):
        self.script = mod.build("/tmp/dry-ingest")
        self.steps = yaml.safe_load(mod.WORKFLOW.read_text(encoding="utf-8"))["jobs"]["refresh"]["steps"]

    def test_every_non_publishing_run_step_is_replayed_in_order(self):
        names = [s["name"] for s in self.steps if "run" in s and s["name"] != mod.PUBLISH_STEP]
        replayed = re.findall(r"^echo '::group::(.*)'$", self.script, re.M)
        self.assertEqual(replayed, names)
        self.assertIn("Unit and ingestion tests", replayed)

    def test_publishing_is_removed_and_nothing_can_push(self):
        self.assertNotIn(mod.PUBLISH_STEP, self.script)
        self.assertIsNone(re.search(r"\bgit\s+(push|commit|rebase|add)\b", self.script))
        self.assertNotIn("/tmp/gridiron-ingest", self.script)
        self.assertNotIn("${{", self.script)

    def test_personnel_audit_is_rebuilt_whenever_weekly_lineups_are(self):
        # audit_published_data.mjs requires weekly.generatedOn == personnel.generatedOn,
        # so any refresh that rewrites the weekly file must rewrite the audit after it
        # and before the data audit runs.
        def pos(needle):  # first command line (not comment) that runs it
            m = re.search(r"^(?!\s*#).*" + re.escape(needle), self.script, re.M)
            self.assertIsNotNone(m, needle)
            return m.start()
        weekly = pos("scripts/refresh_weekly_lineups.py")
        personnel = pos("scripts/audit_all_fbs_roles.py")
        audit = pos("npm run audit:data")
        self.assertLess(weekly, personnel)
        self.assertLess(personnel, audit)
        self.assertIn("--out public/data/personnel-audit-2026.json --strict", self.script)

    def test_refresh_job_installs_what_its_own_tests_import(self):
        # This file imports yaml and the refresh job runs it on a clean Python. Without the
        # install, every scheduled refresh stopped at its test step and published nothing.
        runs = [s.get("run", "") for s in self.steps]
        tests = next(i for i, r in enumerate(runs) if "unittest discover" in r)
        self.assertTrue(any(re.search(r"pip install .*pyyaml==", r) for r in runs[:tests]))

    def test_ci_replay_does_not_lend_the_job_its_own_parser(self):
        ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        replay = next(s["run"] for j in ci["jobs"].values() for s in j["steps"] if "bash /tmp/refresh-dry-run.sh" in s.get("run", ""))
        self.assertRegex(replay, r"(?s)refresh_dry_run\.py.*pip uninstall .*pyyaml.*bash /tmp/refresh-dry-run\.sh")

    def test_every_rebuilt_data_file_is_published(self):
        # A rebuilt file left out of the commit makes `git rebase` refuse to run, so nothing is published.
        publish = next(s["run"] for s in self.steps if s.get("name") == mod.PUBLISH_STEP)
        added = re.search(r"git add ((?:.*\\\n)*.*)", publish).group(1).replace("\\\n", " ").split()
        built = "\n".join(s.get("run", "") for s in self.steps if s.get("name") != mod.PUBLISH_STEP)
        written = {re.sub(r"\$\{year\}", y, path)
                   for path in re.findall(r'--(?:evaluation-)?out(?:-dir)? "?(public/data/[^\s")]+)', built)
                   for y in ("2025", "2026")}
        self.assertIn("public/data/personnel-audit-2026.json", written)
        self.assertEqual(sorted(w for w in written if w not in added and w + "/" not in added), [])

    def test_refuses_a_workflow_without_the_known_publish_step(self):
        original = mod.PUBLISH_STEP
        try:
            mod.PUBLISH_STEP = "no such step"
            with self.assertRaises(SystemExit):
                mod.build("/tmp/dry-ingest")
        finally:
            mod.PUBLISH_STEP = original


if __name__ == "__main__":
    unittest.main()
