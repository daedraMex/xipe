"""Run the checks of the areas a change touched, the same way in cocinar and verificar."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..project import AreaSpec, ProjectConfig
from .shell import Runner

CHECK_TIMEOUT_SECONDS = 30 * 60
LOG_TAIL_CHARS = 6000


@dataclass(frozen=True)
class CheckRun:
    area: str
    script: str
    passed: bool
    output: str


def run_checks(
    project: ProjectConfig, repo: Path, changed: Iterable[str], runner: Runner
) -> tuple[CheckRun, ...]:
    runs = []
    for area in project.select_areas(changed):
        runs.append(_run_area(area, repo, runner))
    return tuple(runs)


def _run_area(area: AreaSpec, repo: Path, runner: Runner) -> CheckRun:
    script = repo / area.check
    if not script.is_file():
        return CheckRun(area.name, area.check, False, f"{area.check} does not exist")
    result = runner(["bash", area.check], cwd=repo, timeout=CHECK_TIMEOUT_SECONDS)
    output = (result.out + ("\n" + result.err if result.err else ""))[-LOG_TAIL_CHARS:]
    return CheckRun(area.name, area.check, result.code == 0, output)


def checks_log(runs: Iterable[CheckRun]) -> str:
    parts = []
    for run in runs:
        status = "PASSED" if run.passed else "FAILED"
        parts.append(f"===== {run.area}: {run.script} {status} =====\n{run.output.rstrip()}\n")
    return "\n".join(parts)
