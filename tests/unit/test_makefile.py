from pathlib import Path


def test_should_provide_reviewer_make_targets() -> None:
    makefile_path = Path("Makefile")

    content = makefile_path.read_text()

    for target in ["install", "test", "review", "run", "worker", "docs", "clean"]:
        assert f"{target}:" in content

    assert "uv sync --locked --group dev" in content
    assert "uv run pre-commit run --all-files" in content
    assert "uv run pytest" in content
    assert "INTERNAL_API_TOKEN=dev-token" in content
    assert "DELIVERY_WORKER_ENABLED=true" in content
    assert "http://127.0.0.1:8000/docs" in content
