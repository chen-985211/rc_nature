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
