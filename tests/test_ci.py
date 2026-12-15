import re
from pathlib import Path

# Xipe's own CI. In commerce-platform these tests checked a "Factory" job gated on
# tools/factory changes; here the whole repo is the factory, so the job always runs.
CI = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"


def _xipe_job() -> str:
    text = CI.read_text()
    match = re.search(r"^  xipe:\n(.*?)(?=^  \S|\Z)", text, re.MULTILINE | re.DOTALL)
    assert match, "ci.yml has no xipe job"
    return match.group(1)


def test_ci_has_a_xipe_job_named_for_the_required_check():
    assert "    name: Xipe\n" in _xipe_job()


def test_xipe_job_checks_the_lock_lint_format_and_tests():
    job = _xipe_job()
    for command in (
        "uv lock --check",
        "uv run --locked ruff check .",
        "uv run --locked ruff format --check .",
        "uv run --locked pytest -q",
    ):
        assert f"run: {command}\n" in job, command


def test_xipe_job_runs_every_check_unconditionally():
    # A skipped step would let a required check pass without testing anything.
    assert "if:" not in _xipe_job()


def test_ci_token_is_read_only():
    assert re.search(r"^permissions:\n  contents: read\n", CI.read_text(), re.MULTILINE)


def test_xipe_job_pins_every_action_to_a_commit_sha():
    uses = re.findall(r"uses: (\S+)", _xipe_job())
    assert uses
    for ref in uses:
        assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", ref), ref
