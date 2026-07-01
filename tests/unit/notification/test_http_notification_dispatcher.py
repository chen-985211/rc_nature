import httpx
import pytest

from notification_service.domain.models import TargetRequest
from notification_service.infrastructure.dispatchers import HttpNotificationDispatcher


def test_should_dispatch_target_request_with_json_body(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []

    def fake_request(**kwargs: object) -> httpx.Response:
        calls.append(kwargs)
        return httpx.Response(status_code=202)

    monkeypatch.setattr(httpx, "request", fake_request)
    dispatcher = HttpNotificationDispatcher(timeout_seconds=3.0)

    result = dispatcher.dispatch(
        TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"event_id": "evt_123"},
        )
    )

    assert result.status_code == 202
    assert result.error_message is None
    assert calls == [
        {
            "method": "POST",
            "url": "https://vendor.example.com/callback",
            "headers": {"Content-Type": "application/json"},
            "json": {"event_id": "evt_123"},
            "timeout": 3.0,
        }
    ]


def test_should_not_send_json_body_when_body_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []

    def fake_request(**kwargs: object) -> httpx.Response:
        calls.append(kwargs)
        return httpx.Response(status_code=204)

    monkeypatch.setattr(httpx, "request", fake_request)
    dispatcher = HttpNotificationDispatcher(timeout_seconds=3.0)

    result = dispatcher.dispatch(
        TargetRequest(
            url="https://vendor.example.com/callback",
            method="GET",
            headers={},
            body=None,
        )
    )

    assert result.status_code == 204
    assert "json" not in calls[0]


def test_should_convert_timeout_to_dispatch_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_request(**_: object) -> httpx.Response:
        raise httpx.TimeoutException("request timed out")

    monkeypatch.setattr(httpx, "request", fake_request)
    dispatcher = HttpNotificationDispatcher(timeout_seconds=3.0)

    result = dispatcher.dispatch(
        TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={},
            body={"event_id": "evt_123"},
        )
    )

    assert result.status_code is None
    assert result.error_message == "timeout: request timed out"
