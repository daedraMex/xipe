"""Machine 1, Cocinar: run the Constructor on the ticket and package the result.

It has the model keys and a read-only GitHub token, never the Bot. Its output is
an artifact folder that the other two machines read.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..project import (
    BASE_PROTECTED_FILES,
    BASE_PROTECTED_NAME_PATTERNS,
    BASE_PROTECTED_NAMES,
    BASE_PROTECTED_PREFIXES,
    ProjectConfig,
    load_project_config,
)
from ..rulebook import compose_builder_prompt
from ..tickets import Ticket, branch_name
from .checks import CheckRun, checks_log, run_checks
from .shell import Runner, must

STRONG_LABEL = "strong-model"
DEPENDENCIES_LABEL = "dependencies"
MAX_ATTEMPTS = 3
AGENT_TIMEOUT_SECONDS = 40 * 60
DECISIONS = "DECISIONS.md"
OPEN_QUESTION = "OPEN QUESTION:"
# Never handed to the agent: GitHub tokens and anything the Bot would use.
SECRET_ENV = ("GITHUB_TOKEN", "GH_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")

Agent = Callable[[str, str, Path, Mapping[str, str]], int]


@dataclass
class CookResult:
    ticket: int
    title: str
    branch: str
    model: str
    base_sha: str
    status: str  # ok | open_question | no_changes | checks_failed
    attempts: int
    changed: list[str] = field(default_factory=list)
    open_question: str = ""
    summary: str = ""
    allow_dependencies: bool = False


def ticket_from_issue(issue: Mapping[str, Any]) -> tuple[Ticket, list[str]]:
    labels = frozenset(label["name"] for label in issue.get("labels", []))
    ticket = Ticket(
        number=int(issue["number"]),
        title=str(issue["title"]),
        body=str(issue.get("body") or ""),
        labels=labels,
    )
    comments = [str(c.get("body") or "") for c in issue.get("comments", [])]
    return ticket, comments


def opencode_config(project: ProjectConfig) -> str:
    """Builder permissions: no git writes, no web, no protected paths (verificar re-checks)."""
    deny: dict[str, str] = {"*": "allow", "*.env": "deny", "*.env.*": "deny"}
    for path in (*sorted(BASE_PROTECTED_FILES), *project.check_scripts(), *project.protected):
        deny[path + "*" if path.endswith("/") else path] = "deny"
    for prefix in BASE_PROTECTED_PREFIXES:
        deny[prefix + "*"] = "deny"
    for name in (*sorted(BASE_PROTECTED_NAMES), *BASE_PROTECTED_NAME_PATTERNS):
        deny["*" + name] = "deny"
    permission = {
        "bash": {
            "*": "allow",
            "git push*": "deny",
            "git commit*": "deny",
            "git config*": "deny",
            "git merge*": "deny",
            "git rebase*": "deny",
            "git *--force*": "deny",
            "env": "deny",
            "printenv*": "deny",
        },
        "edit": deny,
        "read": {"*": "allow", "*.env": "deny", "*.env.*": "deny"},
        "external_directory": {"*": "deny"},
        "task": {"*": "deny"},
        "question": "deny",
        "webfetch": "deny",
    }
    config = {
        "$schema": "https://opencode.ai/config.json",
        "permission": permission,
        "agent": {"build": {"permission": permission}},
        "default_agent": "build",
    }
    return json.dumps(config)


def opencode_agent(runner: Runner, opencode_bin: str = "opencode") -> Agent:
    def run_agent(model: str, prompt: str, repo: Path, env: Mapping[str, str]) -> int:
        result = runner(
            [opencode_bin, "run", "--model", model, prompt],
            cwd=repo,
            env=env,
            timeout=AGENT_TIMEOUT_SECONDS,
        )
        print(f"opencode exited with {result.code}")
        return result.code

    return run_agent


def agent_env(base: Mapping[str, str], config: str) -> dict[str, str]:
    env = {k: v for k, v in base.items() if k not in SECRET_ENV}
    env["OPENCODE_CONFIG_CONTENT"] = config
    # The repo's AGENTS.md is already in the prompt; its opencode.json must not widen
    # the permissions above, and global sources stay off (#153 in the old factory).
    env["OPENCODE_DISABLE_PROJECT_CONFIG"] = "1"
    env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"
    env["OPENCODE_DISABLE_EXTERNAL_SKILLS"] = "1"
    return env


def changed_paths(repo: Path, runner: Runner) -> list[str]:
    must(runner(["git", "add", "-A"], cwd=repo), "git add")
    out = must(runner(["git", "diff", "--cached", "--name-only"], cwd=repo), "git diff").out
    return [line for line in out.splitlines() if line and line != DECISIONS]


def cook(
    repo: Path,
    issue: Mapping[str, Any],
    out: Path,
    *,
    base_sha: str,
    runner: Runner,
    agent: Agent,
    env: Mapping[str, str] | None = None,
) -> CookResult:
    project = load_project_config(repo)
    ticket, comments = ticket_from_issue(issue)
    model = (
        project.models.strong_builder if STRONG_LABEL in ticket.labels else project.models.builder
    )
    branch = branch_name(ticket)
    agents_file = repo / "AGENTS.md"
    agents_md = agents_file.read_text(encoding="utf-8") if agents_file.is_file() else ""
    config = opencode_config(project)
    run_env = agent_env(env if env is not None else os.environ, config)

    out.mkdir(parents=True, exist_ok=True)
    feedback = ""
    runs: tuple[CheckRun, ...] = ()
    changed: list[str] = []
    status = "checks_failed"
    question = ""
    attempts = 0
    while attempts < MAX_ATTEMPTS:
        attempts += 1
        prompt = compose_builder_prompt(
            project, ticket, branch=branch, model=model, agents_md=agents_md, comments=comments
        )
        if feedback:
            prompt += "\n## Checks are still failing\n\n```\n" + feedback + "\n```\n\nFix them.\n"
        agent(model, prompt, repo, run_env)
        question = _open_question(repo)
        if question:
            status = "open_question"
            break
        changed = changed_paths(repo, runner)
        if not changed:
            status = "no_changes"
            break
        runs = run_checks(project, repo, changed, runner)
        if all(run.passed for run in runs):
            status = "ok"
            break
        feedback = checks_log(r for r in runs if not r.passed)

    decisions = repo / DECISIONS
    summary = ""
    if decisions.is_file():
        text = decisions.read_text(encoding="utf-8")
        (out / DECISIONS).write_text(text, encoding="utf-8")
        summary = _summary(text)
        decisions.unlink()
    changed = changed_paths(repo, runner) if status != "open_question" else changed
    patch = must(runner(["git", "diff", "--cached", "--binary"], cwd=repo), "git diff").out
    (out / "patch.diff").write_text(patch, encoding="utf-8")
    (out / "checks.log").write_text(checks_log(runs), encoding="utf-8")
    result = CookResult(
        ticket=ticket.number,
        title=ticket.title,
        branch=branch,
        model=model,
        base_sha=base_sha,
        status=status,
        attempts=attempts,
        changed=changed,
        open_question=question,
        summary=summary,
        allow_dependencies=DEPENDENCIES_LABEL in ticket.labels,
    )
    (out / "result.json").write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    return result


def _open_question(repo: Path) -> str:
    decisions = repo / DECISIONS
    if not decisions.is_file():
        return ""
    lines = decisions.read_text(encoding="utf-8").splitlines()
    first = next((line for line in lines if line.strip()), "")
    return first.strip() if first.strip().startswith(OPEN_QUESTION) else ""


def _summary(text: str) -> str:
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip().lower() == "# summary")
    except StopIteration:
        return ""
    body = []
    for line in lines[start + 1 :]:
        if line.startswith("# "):
            break
        body.append(line)
    return "\n".join(body).strip()[:3000]
