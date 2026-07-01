from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from notification_service.domain.models import (
    DeliveryAttempt,
    NotificationTask,
    TargetRequest,
    TaskStatus,
)
from notification_service.interfaces.api import create_app, create_sqlalchemy_repositories


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as test_client:
        yield test_client


def test_should_reject_missing_internal_token(client: TestClient) -> None:
    response = client.post("/notifications", json=valid_payload())

    assert response.status_code == 401


def test_should_reject_invalid_internal_token(client: TestClient) -> None:
    response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "wrong-token"},
        json=valid_payload(),
    )

    assert response.status_code == 401


def test_should_accept_notification_submission(client: TestClient) -> None:
    response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=valid_payload(),
    )

    assert response.status_code == 202
    assert response.json() == {
        "task_id": "task_1",
        "status": "pending",
    }


def test_should_reject_invalid_url(client: TestClient) -> None:
    payload = valid_payload()
    payload["url"] = "ftp://vendor.example.com/callback"

    response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=payload,
    )

    assert response.status_code == 422


def test_should_reject_invalid_method(client: TestClient) -> None:
    payload = valid_payload()
    payload["method"] = "TRACE"

    response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=payload,
    )

    assert response.status_code == 422


def test_should_reject_invalid_max_attempts(client: TestClient) -> None:
    payload = valid_payload()
    payload["max_attempts"] = 11

    response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=payload,
    )

    assert response.status_code == 422


def test_should_reject_missing_internal_token_when_querying_status(client: TestClient) -> None:
    response = client.get("/notifications/task_1")

    assert response.status_code == 401


def test_should_reject_invalid_internal_token_when_querying_status(client: TestClient) -> None:
    response = client.get(
        "/notifications/task_1",
        headers={"X-Internal-Token": "wrong-token"},
    )

    assert response.status_code == 401


def test_should_get_notification_status(client: TestClient) -> None:
    submit_response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=valid_payload(),
    )
    task_id = submit_response.json()["task_id"]

    response = client.get(
        f"/notifications/{task_id}",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "task_1",
        "status": "pending",
        "attempt_count": 0,
        "max_attempts": 5,
        "last_error": None,
        "next_attempt_at": None,
    }


def test_should_return_404_for_missing_notification(client: TestClient) -> None:
    response = client.get(
        "/notifications/missing_task",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 404


def test_should_get_notification_after_app_recreation(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as first_client:
        submit_response = first_client.post(
            "/notifications",
            headers={"X-Internal-Token": "secret-token"},
            json=valid_payload(),
        )
    task_id = submit_response.json()["task_id"]

    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as second_client:
        response = second_client.get(
            f"/notifications/{task_id}",
            headers={"X-Internal-Token": "secret-token"},
        )

    assert response.status_code == 200
    assert response.json()["task_id"] == task_id
    assert response.json()["status"] == "pending"


def test_should_reject_missing_internal_token_when_querying_attempts(client: TestClient) -> None:
    response = client.get("/notifications/task_1/attempts")

    assert response.status_code == 401


def test_should_return_404_when_querying_attempts_for_missing_task(client: TestClient) -> None:
    response = client.get(
        "/notifications/missing_task/attempts",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 404


def test_should_return_empty_attempts_for_task_without_attempts(client: TestClient) -> None:
    submit_response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=valid_payload(),
    )
    task_id = submit_response.json()["task_id"]

    response = client.get(
        f"/notifications/{task_id}/attempts",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 200
    assert response.json() == {"task_id": task_id, "attempts": []}


def test_should_return_delivery_attempts_for_task(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    task_repository, attempt_repository = create_sqlalchemy_repositories(database_url)
    task_repository.save(create_task(task_id="task_123"))
    attempt_repository.save(create_attempt(attempt_no=1, status_code=503, success=False))
    attempt_repository.save(create_attempt(attempt_no=2, status_code=204, success=True))

    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as test_client:
        response = test_client.get(
            "/notifications/task_123/attempts",
            headers={"X-Internal-Token": "secret-token"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "task_123",
        "attempts": [
            {
                "attempt_id": "task_123_attempt_1",
                "attempt_no": 1,
                "started_at": "2026-07-01T12:00:01",
                "finished_at": "2026-07-01T12:00:02",
                "status_code": 503,
                "success": False,
                "error_message": "HTTP 503",
            },
            {
                "attempt_id": "task_123_attempt_2",
                "attempt_no": 2,
                "started_at": "2026-07-01T12:00:02",
                "finished_at": "2026-07-01T12:00:03",
                "status_code": 204,
                "success": True,
                "error_message": None,
            },
        ],
    }


def test_should_reject_missing_internal_token_when_querying_dead_letter(
    client: TestClient,
) -> None:
    response = client.get("/notifications/dead-letter")

    assert response.status_code == 401


def test_should_return_dead_letter_tasks_with_limit(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    task_repository, _ = create_sqlalchemy_repositories(database_url)
    task_repository.save(create_task(task_id="dead_1", status=TaskStatus.DEAD_LETTER))
    task_repository.save(create_task(task_id="failed_1", status=TaskStatus.FAILED))
    task_repository.save(create_task(task_id="dead_2", status=TaskStatus.DEAD_LETTER))

    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as test_client:
        response = test_client.get(
            "/notifications/dead-letter?limit=1",
            headers={"X-Internal-Token": "secret-token"},
        )

    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["task_id"] in {"dead_1", "dead_2"}
    assert body["items"][0]["status"] == "dead_letter"
    assert body["items"][0]["last_error"] == "HTTP 503"


def test_should_reject_missing_internal_token_when_requesting_retry(
    client: TestClient,
) -> None:
    response = client.post("/notifications/task_123/retry")

    assert response.status_code == 401


def test_should_return_404_when_retrying_missing_task(client: TestClient) -> None:
    response = client.post(
        "/notifications/missing_task/retry",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 404


def test_should_return_409_when_retrying_non_retryable_state(client: TestClient) -> None:
    submit_response = client.post(
        "/notifications",
        headers={"X-Internal-Token": "secret-token"},
        json=valid_payload(),
    )
    task_id = submit_response.json()["task_id"]

    response = client.post(
        f"/notifications/{task_id}/retry",
        headers={"X-Internal-Token": "secret-token"},
    )

    assert response.status_code == 409


def test_should_request_manual_retry_for_dead_letter_task(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    task_repository, _ = create_sqlalchemy_repositories(database_url)
    task_repository.save(create_task(task_id="task_123", status=TaskStatus.DEAD_LETTER))

    with TestClient(
        create_app(internal_api_token="secret-token", database_url=database_url)
    ) as test_client:
        response = test_client.post(
            "/notifications/task_123/retry",
            headers={"X-Internal-Token": "secret-token"},
        )

    assert response.status_code == 202
    body = response.json()
    assert body["task_id"] == "task_123"
    assert body["status"] == "retrying"
    assert body["next_attempt_at"] is not None
    saved_task = task_repository.get("task_123")
    assert saved_task is not None
    assert saved_task.status == TaskStatus.RETRYING
    assert saved_task.last_error == "HTTP 503"


def valid_payload() -> dict[str, object]:
    return {
        "url": "https://vendor.example.com/callback",
        "method": "POST",
        "headers": {
            "Authorization": "Bearer token",
            "Content-Type": "application/json",
        },
        "body": {
            "event_id": "evt_123",
            "user_id": "user_456",
        },
        "idempotency_key": "signup_evt_123",
        "max_attempts": 5,
    }


def create_task(
    *,
    task_id: str,
    status: TaskStatus = TaskStatus.PENDING,
) -> NotificationTask:
    return NotificationTask(
        id=task_id,
        target_request=TargetRequest(
            url=f"https://vendor.example.com/{task_id}",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"task_id": task_id},
        ),
        status=status,
        attempt_count=5 if status in {TaskStatus.FAILED, TaskStatus.DEAD_LETTER} else 0,
        max_attempts=5,
        idempotency_key=task_id,
        last_error="HTTP 503" if status in {TaskStatus.FAILED, TaskStatus.DEAD_LETTER} else None,
    )


def create_attempt(
    *,
    attempt_no: int,
    status_code: int,
    success: bool,
) -> DeliveryAttempt:
    return DeliveryAttempt(
        id=f"task_123_attempt_{attempt_no}",
        task_id="task_123",
        attempt_no=attempt_no,
        started_at=datetime(2026, 7, 1, 12, 0, attempt_no),
        finished_at=datetime(2026, 7, 1, 12, 0, attempt_no + 1),
        status_code=status_code,
        success=success,
        error_message=None if success else f"HTTP {status_code}",
    )
