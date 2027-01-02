"""Machine 2, Verificar: no secrets. Re-check the patch from scratch with Xipe's code.

It applies the patch to a clean checkout of the same base commit, rejects any
protected path using the project config read from that base (the patch cannot
change it: ``xipe.toml`` is protected), and runs the touched areas' checks again
without anything the agent left on its machine.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..project import ProjectConfigError, load_project_config
from .checks import checks_log, run_checks
from .shell import Runner, must

STATUS_TEXT = {
    "open_question": "the Constructor stopped with an open question",
    "no_changes": "the Constructor made no changes",
    "checks_failed": "the checks still failed after every attempt",
    "review_failed": "the Revisor changed the worktree, so its review cannot be trusted",
}
# Statuses that still deliver a PR. "stuck": the Revisor's findings are still pending
# after the last Ronda; the PR opens marked as stuck and never merges on its own.
DELIVERABLE = frozenset({"ok", "stuck"})


@dataclass
class Verdict:
    deliver: bool
    reason: str
    changed: list[str] = field(default_factory=list)
    protected: list[str] = field(default_factory=list)
    stuck: bool = False


def verify(repo: Path, artifact: Path, out: Path, *, runner: Runner) -> Verdict:
    out.mkdir(parents=True, exist_ok=True)
    verdict = _verify(repo, artifact, out, runner)
    (out / "verdict.json").write_text(json.dumps(asdict(verdict), indent=2), encoding="utf-8")
    return verdict


def _verify(repo: Path, artifact: Path, out: Path, runner: Runner) -> Verdict:
    result = json.loads((artifact / "result.json").read_text(encoding="utf-8"))
    if result["status"] not in DELIVERABLE:
        reason = STATUS_TEXT.get(result["status"], result["status"])
        if result.get("open_question"):
            reason += f": {result['open_question']}"
        return Verdict(False, reason)
    try:
        project = load_project_config(repo)
    except ProjectConfigError as exc:
        return Verdict(False, str(exc))
    patch = artifact / "patch.diff"
    applied = runner(["git", "apply", "--index", "--whitespace=nowarn", str(patch)], cwd=repo)
    if applied.code != 0:
        return Verdict(False, f"the patch does not apply on the base commit: {applied.err.strip()}")
    changed = [
        line
        for line in must(
            runner(["git", "diff", "--cached", "--name-only"], cwd=repo), "git diff"
        ).out.splitlines()
        if line
    ]
    if not changed:
        return Verdict(False, "the patch is empty")
    protected = [
        p
        for p in changed
        if project.is_protected(p, allow_dependencies=bool(result.get("allow_dependencies")))
    ]
    if protected:
        return Verdict(
            False,
            "the change touches protected paths: " + ", ".join(protected),
            changed,
            protected,
        )
    runs = run_checks(project, repo, changed, runner)
    (out / "checks.log").write_text(checks_log(runs), encoding="utf-8")
    failed = [run.area for run in runs if not run.passed]
    if failed:
        reason = "the checks failed on a clean checkout: " + ", ".join(failed)
        return Verdict(False, reason, changed)
    if result["status"] == "stuck":
        return Verdict(
            True,
            "patch applies, no protected paths, checks pass; the Revisor's findings are pending",
            changed,
            stuck=True,
        )
    return Verdict(True, "patch applies, no protected paths, checks pass", changed)
