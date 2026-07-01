.PHONY: install test review run worker docs clean

install:
	uv sync --locked --group dev

test:
	uv run pytest

review: install
	uv run pre-commit run --all-files

run:
	INTERNAL_API_TOKEN=dev-token uv run uvicorn notification_service.main:app --reload

worker:
	INTERNAL_API_TOKEN=dev-token \
	DELIVERY_WORKER_ENABLED=true \
	DELIVERY_WORKER_INTERVAL_SECONDS=2 \
	DELIVERY_WORKER_BATCH_SIZE=10 \
	uv run uvicorn notification_service.main:app --reload

docs:
	@echo "Open http://127.0.0.1:8000/docs after running make run or make worker"

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	find src tests -type d -name __pycache__ -prune -exec rm -rf {} +
