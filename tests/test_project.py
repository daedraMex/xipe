from pathlib import Path

import pytest

from factory import diff
from factory.project import (
    CONFIG_FILE,
    DEFAULT_BUILDER,
    DEFAULT_REVIEWER,
    DEFAULT_STRONG_BUILDER,
    ProjectConfigError,
    load_project_config,
    model_family,
    parse_project_config,
)

ROOT = Path(__file__).resolve().parents[1]
COMMERCE_EXAMPLE = ROOT / "docs" / "projects" / "commerce-platform.xipe.toml"


def _load(tmp_path: Path, text: str):
    (tmp_path / CONFIG_FILE).write_text(text, encoding="utf-8")
    return load_project_config(tmp_path)


def _commerce(tmp_path: Path):
    return _load(tmp_path, COMMERCE_EXAMPLE.read_text(encoding="utf-8"))


# --- defaults and areas ------------------------------------------------------------


def test_repo_without_config_gets_defaults(tmp_path):
    project = load_project_config(tmp_path, default_name="cv")

    assert project.name == "cv"
    assert project.approval == "duena"
    assert project.figma is True
    assert project.models.builder == DEFAULT_BUILDER
    assert project.models.strong_builder == DEFAULT_STRONG_BUILDER
    assert project.models.reviewer == DEFAULT_REVIEWER


def test_project_without_areas_checks_the_whole_repo_with_scripts_check(tmp_path):
    project = _load(tmp_path, '[project]\nname = "CV"\napproval = "automatico"\n')

    selected = project.select_areas(["src/pages/index.astro", "README.md"])

    assert [(a.name, a.check) for a in selected] == [("repo", "scripts/check.sh")]
    assert project.is_protected("scripts/check.sh")


def test_project_with_areas_runs_only_touched_areas(tmp_path):
    project = _commerce(tmp_path)

    assert [a.name for a in project.select_areas(["backend/apps/catalog/views.py"])] == ["backend"]
    assert [a.name for a in project.select_areas(["web/console/src/app/page.tsx"])] == ["console"]
    assert [a.name for a in project.select_areas(["packages/api-client/openapi.json"])] == [
        "console"
    ]
    assert [
        a.name
        for a in project.select_areas(["backend/apps/x.py", "packages/api-client/openapi.json"])
    ] == ["backend", "console"]


def test_change_outside_every_area_runs_every_area(tmp_path):
    project = _commerce(tmp_path)

    assert [a.name for a in project.select_areas(["docs/factory.md"])] == ["backend", "console"]


def test_commerce_areas_match_todays_hardcoded_areas(tmp_path):
    from factory.areas import AREAS

    project = _commerce(tmp_path)

    assert [(a.name, a.check, a.port) for a in project.areas] == [
        (area.name, area.script.as_posix(), area.port) for area in AREAS
    ]


# --- protected paths ---------------------------------------------------------------

BASE_PROTECTED = [
    "xipe.toml",
    ".github/workflows/ci.yml",
    ".opencode/agent.md",
    "docs/adr/0001-x.md",
    "AGENTS.md",
    "REVIEW.md",
    "CLAUDE.md",
    "web/conftest.py",
    "backend/ruff.toml",
    "web/console/eslint.config.mjs",
    "lighthouserc.json",
    "opencode.factory.json",
    "package-lock.json",
    "web/package.json",
    "pnpm-lock.yaml",
    "uv.lock",
    "gradle/libs.versions.toml",
]


@pytest.mark.parametrize("path", BASE_PROTECTED)
def test_base_protected_paths_apply_to_every_project(tmp_path, path):
    project = load_project_config(tmp_path)

    assert project.is_protected(path)


def test_dependency_label_unlocks_only_dependency_files(tmp_path):
    project = load_project_config(tmp_path)

    assert not project.is_protected("package-lock.json", allow_dependencies=True)
    assert project.is_protected("AGENTS.md", allow_dependencies=True)


def test_declared_check_scripts_are_protected(tmp_path):
    project = _commerce(tmp_path)

    assert project.is_protected("backend/scripts/check.sh")
    assert project.is_protected("web/console/scripts/check.sh")


def test_project_can_add_protected_paths(tmp_path):
    project = _load(tmp_path, '[paths]\nprotected = ["src/content/", "astro.config.mjs"]\n')

    assert project.is_protected("src/content/cv.json")
    assert project.is_protected("astro.config.mjs")
    assert not project.is_protected("src/pages/index.astro")


def test_removing_a_base_protected_path_is_rejected(tmp_path):
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, '[paths]\nprotected = ["!AGENTS.md"]\n')

    assert error.value.field == "paths.protected[0]"
    assert "only add" in error.value.reason


def test_an_unprotect_key_is_rejected_with_a_clear_reason(tmp_path):
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, '[paths]\nunprotected = [".github/"]\n')

    assert error.value.field == "paths.unprotected"
    assert "only add protected paths" in error.value.reason


COMMERCE_PARITY = [
    ".github/workflows/ci.yml",
    "tools/factory/src/factory/main.py",
    "backend/scripts/check.sh",
    "backend/tests/architecture/test_layers.py",
    "web/console/scripts/check.sh",
    ".opencode/x.md",
    "docs/adr/0035-label-links.md",
    "AGENTS.md",
    "REVIEW.md",
    "backend/conftest.py",
    "backend/.importlinter",
    "web/console/eslint.config.mjs",
    "web/console/package.json",
    "pnpm-lock.yaml",
    "backend/pyproject.toml",
    "opencode.factory.json",
    "backend/apps/catalog/views.py",
    "web/console/src/app/page.tsx",
    "docs/factory.md",
    "backend/scripts/seed.py",
    "web/console/scripts/other.sh",
]


@pytest.mark.parametrize("path", COMMERCE_PARITY)
def test_commerce_example_protects_what_the_factory_protects_today(tmp_path, path):
    project = _commerce(tmp_path)

    assert project.is_protected(path) == diff.is_protected_path(path)


def test_commerce_example_flags_the_same_sensitive_paths(tmp_path):
    project = _commerce(tmp_path)

    for prefix in diff.SENSITIVE_PREFIXES:
        assert project.is_sensitive(prefix + "x.py")
    assert not project.is_sensitive("backend/apps/catalog/views.py")


# --- models --------------------------------------------------------------------------


def test_model_family_reads_the_vendor():
    assert model_family("deepseek/deepseek-flash") == "deepseek"
    assert model_family("anthropic/claude-sonnet-5-5") == "anthropic"
    assert model_family("openrouter/anthropic/claude-sonnet-5-5") == "anthropic"


def test_reviewer_from_the_builders_family_is_rejected(tmp_path):
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, '[models]\nreviewer = "deepseek/deepseek-v4-pro"\n')

    assert error.value.field == "models.reviewer"
    assert "different family" in error.value.reason


def test_reviewer_from_the_strong_builders_family_is_rejected(tmp_path):
    text = '[models]\nstrong_builder = "anthropic/claude-opus-5-5"\n'
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, text)

    assert "models.strong_builder" in error.value.reason


# --- invalid configuration -----------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ('[project]\napproval = "siempre"\n', "project.approval"),
        ('[project]\nfigma = "si"\n', "project.figma"),
        ('[project]\ncolor = "rojo"\n', "project.color"),
        ('[models]\nbuilder = ""\n', "models.builder"),
        ('[[areas]]\nname = "web"\ncheck = "scripts/check.sh"\n', "areas[0].paths"),
        ('[[areas]]\nname = "web"\npaths = ["web/"]\n', "areas[0].check"),
        ('[[areas]]\nname = "web"\npaths = ["web/"]\ncheck = "../x.sh"\n', "areas[0].check"),
        ('[[areas]]\nname = "web"\npaths = ["web/"]\ncheck = "a.sh"\nport = 0\n', "areas[0].port"),
        (
            '[[areas]]\nname = "a"\npaths = ["a/"]\ncheck = "a.sh"\n'
            '[[areas]]\nname = "a"\npaths = ["b/"]\ncheck = "b.sh"\n',
            "areas[1].name",
        ),
        ('[paths]\nsensitive = "backend/"\n', "paths.sensitive"),
        ("deploy = true\n", "deploy"),
    ],
)
def test_invalid_configuration_names_the_field(tmp_path, text, field):
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, text)

    assert error.value.field == field
    assert str(error.value).startswith(f"{CONFIG_FILE}: {field}: ")


def test_broken_toml_is_reported(tmp_path):
    with pytest.raises(ProjectConfigError) as error:
        _load(tmp_path, "[project\n")

    assert "not valid TOML" in error.value.reason


def test_parse_accepts_a_plain_mapping():
    project = parse_project_config({"project": {"approval": "automatico"}}, default_name="iara")

    assert (project.name, project.approval) == ("iara", "automatico")
