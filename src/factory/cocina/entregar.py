"""Machine 3, Entregar: the Bot's token, no models, and it never runs the repo's code.

It only runs git and gh. It commits the verified patch as the Bot on the ticket's
``nf/<n>-<slug>`` branch, pushes without force, and opens the PR with
``Closes #<n>``. When Verificar said no, it comments on the issue instead.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path

from ..review_step import defang
from .revisar import review_section
from .shell import Runner, must

BRANCH_PREFIX = "nf/"
STUCK_PREFIX = "[atorado] "
FORBIDDEN_BRANCHES = frozenset({"main", "master"})


def run_url(env: Mapping[str, str]) -> str:
    """The Actions run this Cocina is, from the runner's standard variables."""
    parts = [env.get(k, "") for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID")]
    return f"{parts[0]}/{parts[1]}/actions/runs/{parts[2]}" if all(parts) else ""


def pr_body(result: dict, verdict: dict, *, run_link: str = "") -> str:
    summary = defang(result.get("summary") or "(the Constructor wrote no summary)")
    files = "\n".join(f"- `{path}`" for path in verdict.get("changed", []))
    review = review_section(
        result.get("rounds", []),
        bool(verdict.get("stuck")),
        result.get("stuck_reason", ""),
        run_url=run_link,
    )
    reviewer = f" and reviewed by `{result['reviewer']}`" if result.get("reviewer") else ""
    return (
        f"Closes #{result['ticket']}\n\n"
        f"## Summary\n\n{summary}\n\n"
        + (review + "\n" if review else "")
        + f"## Files\n\n{files}\n\n"
        f"Cooked by Xipe with `{result['model']}` in {result['attempts']} attempt(s){reviewer}; "
        "Verificar applied the patch on a clean checkout, found no protected paths and "
        "ran the checks again.\n"
    )


def deliver(
    repo: Path,
    artifact: Path,
    verdict_dir: Path,
    *,
    bot_name: str,
    bot_id: str,
    runner: Runner,
) -> str:
    result = json.loads((artifact / "result.json").read_text(encoding="utf-8"))
    verdict = json.loads((verdict_dir / "verdict.json").read_text(encoding="utf-8"))
    number = str(result["ticket"])
    if not verdict["deliver"]:
        body = f"Xipe did not open a pull request for this ticket: {verdict['reason']}."
        must(runner(["gh", "issue", "comment", number, "--body", body], cwd=repo), "gh comment")
        return "commented"

    branch = result["branch"]
    if not branch.startswith(BRANCH_PREFIX) or branch in FORBIDDEN_BRANCHES:
        raise RuntimeError(f"refusing to push to {branch!r}")
    patch = str(artifact / "patch.diff")
    must(runner(["git", "apply", "--index", "--whitespace=nowarn", patch], cwd=repo), "git apply")
    email = f"{bot_id}+{bot_name}@users.noreply.github.com"
    must(
        runner(
            [
                "git",
                "-c",
                f"user.name={bot_name}",
                "-c",
                f"user.email={email}",
                "commit",
                "-m",
                f"#{number}: {result['title']}",
            ],
            cwd=repo,
        ),
        "git commit",
    )
    must(runner(["git", "push", "origin", f"HEAD:refs/heads/{branch}"], cwd=repo), "git push")
    title = f"#{number}: {result['title']}"
    if verdict.get("stuck"):
        title = STUCK_PREFIX + title
    must(
        runner(
            [
                "gh",
                "pr",
                "create",
                "--base",
                "main",
                "--head",
                branch,
                "--title",
                title,
                "--body",
                pr_body(result, verdict, run_link=run_url(os.environ)),
            ],
            cwd=repo,
        ),
        "gh pr create",
    )
    return "opened"
