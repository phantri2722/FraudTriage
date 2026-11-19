import json
import subprocess
from pathlib import Path

import pytest

from deploy.release_plan import is_ml_path, main, release_plan


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], check=True)

    def commit(path, content="change"):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        subprocess.run(["git", "add", path], check=True)
        subprocess.run(["git", "commit", "-qm", "test change"], check=True)
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    return commit


def test_app_releases_reuse_original_model_across_multiple_deploys(repo):
    model = repo("ml/train.py")
    app = repo("frontend/src/main.js")
    assert release_plan({"release_id": model}, app)["train"] is False
    next_app = repo("backend/app/cases/service.py")
    plan = release_plan({"release_id": app, "model_release_id": model}, next_app)
    assert not plan["train"] and plan["model_release_id"] == model
    assert plan["baseline_release_id"] == app


def test_ml_change_since_last_successful_release_is_not_lost(repo):
    deployed = repo("frontend/src/main.js")
    repo("ml/fraud_ml/features.py")  # This release failed; it never became champion.
    head = repo("frontend/src/main.js", "UI fix after failed release")
    plan = release_plan({"release_id": deployed}, head)
    assert plan["train"] and plan["model_release_id"] == head


def test_first_release_forced_training_and_missing_baseline(repo):
    head = repo("frontend/src/main.js")
    assert release_plan({}, head)["train"]
    assert release_plan({"release_id": head}, head, force_train=True)["train"]
    assert release_plan({"release_id": "a" * 40}, head)["train"]


def test_deployment_orchestration_changes_reuse_model(repo):
    model = repo("ml/train.py")
    repo("deploy/ml_job.py")
    head = repo(".github/workflows/release.yml")
    plan = release_plan({"release_id": model}, head)
    assert plan["train"] is False
    assert plan["model_release_id"] == model


@pytest.mark.parametrize("path,expected", [
    ("ml/train.py", True), ("ml/fraud_ml/features.py", True),
    ("backend/app/scoring/service.py", True), ("deploy/ml_job.py", False),
    ("uv.lock", True), ("backend/pyproject.toml", True),
    ("scripts/download_data.py", True), ("Dockerfile", True),
    ("ml/tests/test_training.py", False), ("ml/tests/test_release_summary.py", False),
    ("ml/notebooks/explore.ipynb", False), ("frontend/src/main.js", False),
    ("backend/app/copilot/service.py", False), ("backend/app/cases/service.py", False),
    ("docs/ml-evaluation.md", False), ("deploy/vm-deploy.sh", False),
])
def test_training_inputs(path, expected):
    assert is_ml_path(path) == expected


@pytest.mark.parametrize("champion", [
    {"release_id": "invalid"}, {"model_release_id": "a" * 40},
    {"release_id": "a" * 40, "model_release_id": "invalid"},
])
def test_invalid_champion_fails_instead_of_reusing_wrong_model(champion):
    with pytest.raises(ValueError):
        release_plan(champion, "b" * 40)


def test_plan_cli_emits_actions_outputs_for_model_reuse(repo, monkeypatch):
    model = repo("ml/train.py")
    head = repo("frontend/src/main.js")
    Path("champion.json").write_text(json.dumps({"release_id": model}))
    monkeypatch.setattr("sys.argv", ["release_plan.py", "--champion", "champion.json", "--head", head])
    main()
    plan = json.loads(Path("release-plan.json").read_text())
    assert plan["train"] is False
    assert plan["model_release_id"] == model
    assert plan["baseline_model_release_id"] == model


def test_release_workflow_wires_reuse_to_vm_and_manifest():
    yaml = pytest.importorskip("yaml")
    workflow = yaml.safe_load(Path(".github/workflows/release.yml").read_text())
    assert set(workflow["jobs"]) == {"images", "ml", "deploy"}
    assert "report_release_id" not in Path(".github/workflows/release.yml").read_text()
    ml = workflow["jobs"]["ml"]
    train = next(step for step in ml["steps"] if step.get("id") == "train")
    assert train["if"] == "steps.plan.outputs.train == 'true'"
    deploy = workflow["jobs"]["deploy"]
    assert set(deploy["needs"]) == {"images", "ml"}
    script = next(step["run"] for step in deploy["steps"]
                  if step.get("name") == "Deploy immutable images and model to VM")
    assert 'runs/$MODEL_RELEASE_ID/model.joblib' in script
    assert '"$dashboard_image" "$MODEL_RELEASE_ID"' in script
    assert 'model_release_id:$model_release_id' in script
    assert 'if [[ "$TRAIN_MODEL" == true ]]' in script
