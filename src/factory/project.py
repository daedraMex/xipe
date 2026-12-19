"""Per-project configuration: how a connected repo wants its tickets cooked.

Each project repo declares, in ``xipe.toml`` at its root, its display name, its
approval level, its areas and their checks, the models of the three roles, extra
protected and sensitive paths, and whether UI tickets need a Figma link. Xipe reads
that file instead of carrying one project written into its code.

The base protected paths live here and apply to every project. A project can only
add to them: an attempt to remove one is a configuration error, never a silent
override. ``xipe.toml`` itself and every check script the project declares are
protected too, so an agent cannot weaken the rules that judge its own work.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Any

CONFIG_FILE = "xipe.toml"
DEFAULT_CHECK = "scripts/check.sh"

APPROVAL_LEVELS = ("automatico", "duena")
DEFAULT_APPROVAL = "duena"

DEFAULT_BUILDER = "deepseek/deepseek-flash"
DEFAULT_STRONG_BUILDER = "deepseek/deepseek-v4-pro"
DEFAULT_REVIEWER = "anthropic/claude-sonnet-5-5"

# Providers that route to other vendors' models: the family is the next segment.
ROUTER_PROVIDERS = frozenset({"openrouter", "opencode", "together", "groq"})

# --- Base protected paths: every project, no exceptions ----------------------------

BASE_PROTECTED_PREFIXES = (
    ".github/",
    ".opencode/",
    # Decisions are the owner's: an agent once edited an ADR past the OpenCode deny.
    "docs/adr/",
)
BASE_PROTECTED_FILES = frozenset(
    {
        CONFIG_FILE,
        "AGENTS.md",
        "CLAUDE.md",
        "REVIEW.md",
        ".pre-commit-config.yaml",
    }
)
# Protected wherever they live: test and check configuration decides what the checks
# see, and lint rules are where a recurring mistake becomes a guard.
BASE_PROTECTED_NAMES = frozenset(
    {
        "conftest.py",
        ".importlinter",
        "pytest.toml",
        ".pytest.toml",
        "pytest.ini",
        ".pytest.ini",
        "setup.cfg",
        "tox.ini",
        "ruff.toml",
        ".ruff.toml",
    }
)
BASE_PROTECTED_NAME_PATTERNS = (
    "eslint.config.*",
    ".eslintrc*",
    "lighthouserc*",
    ".lighthouserc*",
    "opencode*.json",
    "opencode*.jsonc",
)
# Dependency manifests and lockfiles: protected unless the ticket carries the
# dependency label, so a new dependency is always a decision the owner made.
DEPENDENCY_NAMES = frozenset(
    {
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "bun.lockb",
        "pyproject.toml",
        "uv.lock",
        "poetry.lock",
        "Pipfile",
        "Pipfile.lock",
        "libs.versions.toml",
    }
)

_TOP_KEYS = frozenset({"project", "models", "paths", "areas"})
_PROJECT_KEYS = frozenset({"name", "approval", "figma"})
_MODEL_KEYS = frozenset({"builder", "strong_builder", "reviewer"})
_PATH_KEYS = frozenset({"protected", "sensitive"})
_AREA_KEYS = frozenset({"name", "paths", "check", "port", "reports"})


class ProjectConfigError(ValueError):
    """An invalid ``xipe.toml``: names the field and the reason, and nothing is cooked."""

    def __init__(self, field_name: str, reason: str) -> None:
        super().__init__(f"{CONFIG_FILE}: {field_name}: {reason}")
        self.field = field_name
        self.reason = reason


@dataclass(frozen=True)
class AreaSpec:
    """One checkable part of a project: the folders it owns and the script that proves it."""

    name: str
    paths: tuple[str, ...]
    check: str
    port: int | None = None
    reports: tuple[str, ...] = ()

    def owns(self, path: str) -> bool:
        normalized = _normalize(path)
        return any(_matches(normalized, pattern) for pattern in self.paths)


@dataclass(frozen=True)
class Models:
    builder: str = DEFAULT_BUILDER
    strong_builder: str = DEFAULT_STRONG_BUILDER
    reviewer: str = DEFAULT_REVIEWER


@dataclass(frozen=True)
class ProjectConfig:
    name: str
    approval: str = DEFAULT_APPROVAL
    figma: bool = True
    models: Models = field(default_factory=Models)
    protected: tuple[str, ...] = ()
    sensitive: tuple[str, ...] = ()
    areas: tuple[AreaSpec, ...] = ()

    @property
    def effective_areas(self) -> tuple[AreaSpec, ...]:
        """The declared areas, or one area that checks the whole repo."""
        if self.areas:
            return self.areas
        return (AreaSpec(name="repo", paths=("",), check=DEFAULT_CHECK),)

    def select_areas(self, paths: Iterable[str]) -> tuple[AreaSpec, ...]:
        """Areas whose files changed; every area when the change touches none of them."""
        areas = self.effective_areas
        changed = list(paths)
        selected = {area.name for area in areas for path in changed if area.owns(path)}
        if not selected:
            return areas
        return tuple(area for area in areas if area.name in selected)

    def check_scripts(self) -> tuple[str, ...]:
        return tuple(area.check for area in self.effective_areas)

    def is_protected(self, path: str, *, allow_dependencies: bool = False) -> bool:
        """Paths the agent must never change on an unattended run."""
        normalized = _normalize(path)
        if normalized in BASE_PROTECTED_FILES:
            return True
        if any(normalized.startswith(prefix) for prefix in BASE_PROTECTED_PREFIXES):
            return True
        if normalized in self.check_scripts():
            return True
        name = PurePosixPath(normalized).name
        if name in BASE_PROTECTED_NAMES:
            return True
        if any(fnmatchcase(name, pattern) for pattern in BASE_PROTECTED_NAME_PATTERNS):
            return True
        if name in DEPENDENCY_NAMES and not allow_dependencies:
            return True
        return any(_matches(normalized, pattern) for pattern in self.protected)

    def touches_protected(self, paths: Iterable[str], *, allow_dependencies: bool = False) -> bool:
        return any(self.is_protected(p, allow_dependencies=allow_dependencies) for p in paths)

    def is_sensitive(self, path: str) -> bool:
        """Paths a run may change but the owner reads in full; they never merge on their own."""
        normalized = _normalize(path)
        return any(_matches(normalized, pattern) for pattern in self.sensitive)


def model_family(model: str) -> str:
    """``deepseek/deepseek-flash`` → ``deepseek``; routers use the vendor after them."""
    parts = [part for part in model.strip().lower().split("/") if part]
    if not parts:
        return ""
    if parts[0] in ROUTER_PROVIDERS and len(parts) > 2:
        return parts[1]
    return parts[0]


def load_project_config(repo_root: Path, *, default_name: str | None = None) -> ProjectConfig:
    """Read ``xipe.toml`` from the repo root; a repo without one gets the defaults."""
    path = repo_root / CONFIG_FILE
    if not path.is_file():
        return parse_project_config({}, default_name=default_name or repo_root.name)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ProjectConfigError("(file)", f"is not valid TOML ({exc})") from exc
    return parse_project_config(data, default_name=default_name or repo_root.name)


def parse_project_config(data: Mapping[str, Any], *, default_name: str) -> ProjectConfig:
    _reject_unknown(data, _TOP_KEYS, "")

    project = _table(data, "project")
    _reject_unknown(project, _PROJECT_KEYS, "project.")
    name = _string(project.get("name", default_name), "project.name")
    approval = _string(project.get("approval", DEFAULT_APPROVAL), "project.approval")
    if approval not in APPROVAL_LEVELS:
        raise ProjectConfigError(
            "project.approval", f"must be one of {', '.join(APPROVAL_LEVELS)}, not {approval!r}"
        )
    figma = project.get("figma", True)
    if not isinstance(figma, bool):
        raise ProjectConfigError("project.figma", "must be true or false")

    models_table = _table(data, "models")
    _reject_unknown(models_table, _MODEL_KEYS, "models.")
    models = Models(
        builder=_string(models_table.get("builder", DEFAULT_BUILDER), "models.builder"),
        strong_builder=_string(
            models_table.get("strong_builder", DEFAULT_STRONG_BUILDER), "models.strong_builder"
        ),
        reviewer=_string(models_table.get("reviewer", DEFAULT_REVIEWER), "models.reviewer"),
    )
    reviewer_family = model_family(models.reviewer)
    for role in ("builder", "strong_builder"):
        if model_family(getattr(models, role)) == reviewer_family:
            raise ProjectConfigError(
                "models.reviewer",
                f"is from the same family ({reviewer_family}) as models.{role}; "
                "the Revisor must come from a different family than every Constructor",
            )

    paths = _table(data, "paths")
    _reject_unknown(
        paths,
        _PATH_KEYS,
        "paths.",
        hint="a project can only add protected paths, never remove base ones",
    )
    protected = _path_list(paths.get("protected", []), "paths.protected", additive=True)
    sensitive = _path_list(paths.get("sensitive", []), "paths.sensitive", additive=False)

    areas = _areas(data.get("areas", []))

    return ProjectConfig(
        name=name,
        approval=approval,
        figma=figma,
        models=models,
        protected=protected,
        sensitive=sensitive,
        areas=areas,
    )


# --- helpers -----------------------------------------------------------------------


def _normalize(path: str) -> str:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def _matches(path: str, pattern: str) -> bool:
    """A pattern ending in ``/`` is a folder prefix; one with ``*`` is a glob; else exact."""
    if pattern == "":
        return True
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if any(ch in pattern for ch in "*?["):
        return fnmatchcase(path, pattern)
    return path == pattern


def _reject_unknown(
    table: Mapping[str, Any], allowed: frozenset[str], prefix: str, *, hint: str | None = None
) -> None:
    for key in table:
        if key not in allowed:
            reason = f"unknown key; allowed: {', '.join(sorted(allowed))}"
            if hint:
                reason = f"{reason} ({hint})"
            raise ProjectConfigError(f"{prefix}{key}", reason)


def _table(data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = data.get(key, {})
    if not isinstance(value, Mapping):
        raise ProjectConfigError(key, "must be a table")
    return value


def _string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProjectConfigError(field_name, "must be a non-empty string")
    return value.strip()


def _relative_path(value: Any, field_name: str) -> str:
    text = _string(value, field_name)
    normalized = _normalize(text)
    if normalized.startswith("/") or ".." in PurePosixPath(normalized).parts:
        raise ProjectConfigError(field_name, f"must be a path inside the repo, not {text!r}")
    return normalized


def _path_list(value: Any, field_name: str, *, additive: bool) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ProjectConfigError(field_name, "must be a list of paths")
    result = []
    for index, item in enumerate(value):
        item_field = f"{field_name}[{index}]"
        if isinstance(item, str) and item.strip().startswith("!"):
            reason = (
                "cannot remove a path; a project can only add protected paths"
                if additive
                else "cannot negate a path"
            )
            raise ProjectConfigError(item_field, reason)
        result.append(_relative_path(item, item_field))
    return tuple(result)


def _areas(value: Any) -> tuple[AreaSpec, ...]:
    if not isinstance(value, list):
        raise ProjectConfigError("areas", "must be a list of [[areas]] tables")
    areas: list[AreaSpec] = []
    seen: set[str] = set()
    for index, raw in enumerate(value):
        prefix = f"areas[{index}]"
        if not isinstance(raw, Mapping):
            raise ProjectConfigError(prefix, "must be a table")
        _reject_unknown(raw, _AREA_KEYS, f"{prefix}.")
        name = _string(raw.get("name"), f"{prefix}.name")
        if name in seen:
            raise ProjectConfigError(f"{prefix}.name", f"{name!r} is declared twice")
        seen.add(name)
        if "paths" not in raw:
            raise ProjectConfigError(f"{prefix}.paths", "is required")
        paths = _path_list(raw["paths"], f"{prefix}.paths", additive=False)
        if not paths:
            raise ProjectConfigError(f"{prefix}.paths", "needs at least one path")
        if "check" not in raw:
            raise ProjectConfigError(f"{prefix}.check", "is required")
        check = _relative_path(raw["check"], f"{prefix}.check")
        port = raw.get("port")
        if port is not None and (not isinstance(port, int) or isinstance(port, bool) or port <= 0):
            raise ProjectConfigError(f"{prefix}.port", "must be a positive integer")
        reports = _path_list(raw.get("reports", []), f"{prefix}.reports", additive=False)
        areas.append(AreaSpec(name=name, paths=paths, check=check, port=port, reports=reports))
    return tuple(areas)
