from datetime import datetime, timedelta

from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_create_pending_notification_task_with_default_attempts() -> None:
    target_request = TargetRequest(
        url="https://vendor.example.com/callback",
        method="POST",
        headers={"Content-Type": "application/json"},
        body={"event_id": "evt_123"},
    )

    task = NotificationTask.create(
        task_id="task_123",
        target_request=target_request,
        idempotency_key="signup_evt_123",
    )

    assert task.id == "task_123"
    assert task.status == TaskStatus.PENDING
    assert task.max_attempts == 5
    assert task.attempt_count == 0
    assert task.idempotency_key == "signup_evt_123"


def test_should_create_pending_notification_task_with_custom_attempts() -> None:
    target_request = TargetRequest(
        url="https://vendor.example.com/callback",
        method="POST",
        headers={},
        body=None,
    )

    task = NotificationTask.create(
        task_id="task_123",
        target_request=target_request,
        idempotency_key=None,
        max_attempts=3,
    )

    assert task.status == TaskStatus.PENDING
    assert task.max_attempts == 3


def test_retrying_task_should_only_be_deliverable_after_next_attempt_at() -> None:
    now = datetime(2026, 7, 1, 12, 0, 0)
    task = create_task().mark_retrying(
        error_message="HTTP 503",
        next_attempt_at=now + timedelta(minutes=5),
    )

    assert task.is_deliverable(now=now) is False
    assert task.is_deliverable(now=now + timedelta(minutes=5)) is True


def create_task() -> NotificationTask:
    return NotificationTask.create(
        task_id="task_123",
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={},
            body={"event_id": "evt_123"},
        ),
        idempotency_key="signup_evt_123",
    )
