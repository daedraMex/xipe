"""The reusable workflow keeps the three machines apart (ADR-0001)."""

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "cocina.yml"
MODEL_SECRETS = ("DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY")
BOT_SECRETS = ("BOT_PRIVATE_KEY", "BOT_CLIENT_ID")


def jobs():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def text(job) -> str:
    return yaml.safe_dump(job)


def runs_model(job) -> bool:
    body = text(job)
    return any(s in body for s in MODEL_SECRETS) or "opencode" in body


def test_workflow_is_reusable_and_one_cocina_per_repo():
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))

    assert "workflow_call" in workflow["on"]
    assert workflow["concurrency"]["group"] == "xipe-cocina-${{ github.repository }}"
    assert workflow["concurrency"]["cancel-in-progress"] is False
    assert workflow["permissions"] == {}


def test_no_job_that_runs_a_model_has_the_bot():
    for name, job in jobs().items():
        if runs_model(job):
            assert job.get("environment") != "xipe-entregar", name
            assert not any(s in text(job) for s in BOT_SECRETS), name


def test_cocinar_has_model_keys_and_a_read_only_token():
    job = jobs()["cocinar"]

    assert job["environment"] == "xipe-cocinar"
    assert job["permissions"] == {"contents": "read", "issues": "read"}


def test_verificar_has_no_secrets():
    job = jobs()["verificar"]

    assert "environment" not in job
    assert "secrets." not in text(job)
    assert job["permissions"] == {"contents": "read"}


def test_entregar_never_runs_repo_scripts_or_models():
    job = jobs()["entregar"]

    assert job["environment"] == "xipe-entregar"
    assert not runs_model(job)
    for step in job["steps"]:
        command = step.get("run", "")
        assert "check.sh" not in command and "npm" not in command and "bash repo" not in command
        if command:
            allowed = ("echo ", "uv run --project _xipe --frozen xipe entregar")
            assert command.startswith(allowed), command


def test_every_action_is_pinned_by_sha():
    for name, job in jobs().items():
        for step in job["steps"]:
            uses = step.get("uses")
            if uses:
                ref = uses.split("@", 1)[1]
                assert len(ref) == 40 and all(c in "0123456789abcdef" for c in ref), (name, uses)


def test_the_cocina_artifact_is_kept_30_days():
    steps = jobs()["cocinar"]["steps"]
    upload = next(s for s in steps if "upload-artifact" in s.get("uses", ""))
    assert upload["with"]["name"] == "cocina"
    assert upload["with"]["retention-days"] == 30
