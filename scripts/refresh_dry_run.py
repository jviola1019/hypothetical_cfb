#!/usr/bin/env python3
"""Build a dry-run script from the real refresh workflow, so CI can prove the
weekly pipeline passes on today's upstream data without publishing anything.

It reads .github/workflows/refresh-season-data.yml, keeps every `run:` step in
order, and drops the publishing step. It refuses to emit any step that could
push, commit or deploy. The steps are the workflow's own text, not a copy, so
the dry run cannot drift from the production refresh.

    python3 scripts/refresh_dry_run.py --ingest-dir /tmp/gridiron-ingest --out /tmp/refresh-dry-run.sh
"""
from __future__ import annotations
import argparse, re
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/refresh-season-data.yml"
PUBLISH_STEP = "Commit validated observed data only"
EXPRESSIONS = {"${{ job.status }}": "dry-run"}
FORBIDDEN = re.compile(r"\bgit\s+(push|commit|rebase|add)\b|deploy-pages|gh\s+api", re.I)

def build(ingest_dir: str) -> str:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = wf["jobs"]["refresh"]["steps"]
    names = [s.get("name") for s in steps]
    if PUBLISH_STEP not in names:
        raise SystemExit(f"Publishing step {PUBLISH_STEP!r} not found; refusing to guess what to drop")
    out = ["#!/usr/bin/env bash", "set -euo pipefail",
           ': "${GITHUB_STEP_SUMMARY:=/dev/null}"', "export GITHUB_STEP_SUMMARY"]
    for step in steps:
        if "run" not in step or step.get("name") == PUBLISH_STEP:
            continue
        body = step["run"].replace("/tmp/gridiron-ingest", ingest_dir)
        for expr, value in EXPRESSIONS.items():
            body = body.replace(expr, value)
        if "${{" in body:
            raise SystemExit(f"Step {step.get('name')!r} uses an unsupported workflow expression")
        if FORBIDDEN.search(body):
            raise SystemExit(f"Step {step.get('name')!r} would publish; refusing to include it in a dry run")
        if "GRIDIRON_STEP" in body:
            raise SystemExit("Step text collides with the dry-run heredoc delimiter")
        out.append(f"echo '::group::{step.get('name', 'unnamed step')}'")
        # Each workflow step runs in its own shell from its own file, as on GitHub,
        # so a step that reads stdin cannot swallow the rest of this script.
        out.append('step_file="$(mktemp)"')
        out.append("cat > \"$step_file\" <<'GRIDIRON_STEP'")
        out.append(body.rstrip("\n"))
        out.append("GRIDIRON_STEP")
        out.append('bash -euo pipefail "$step_file"')
        out.append("echo '::endgroup::'")
    return "\n".join(out) + "\n"

def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ingest-dir", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    Path(a.out).write_text(build(a.ingest_dir), encoding="utf-8")
    print(f"Dry-run refresh script written to {a.out} (publishing step removed)")

if __name__ == "__main__":
    main()
