from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from notification_service.interfaces.api import create_app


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
