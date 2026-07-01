from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from notification_service.interfaces.api import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(internal_api_token="secret-token")) as test_client:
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
