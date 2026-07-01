from pathlib import Path


def test_should_run_pre_commit_in_github_actions() -> None:
    workflow_path = Path(".github/workflows/ci.yml")

    content = workflow_path.read_text()

    assert "python -m pip install uv==0.9.15" in content
    assert "uv sync --locked --group dev" in content
    assert "uv run pre-commit run --all-files" in content
