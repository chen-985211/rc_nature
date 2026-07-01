from datetime import datetime
from pathlib import Path

from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus
from notification_service.infrastructure.database import (
    create_engine_from_url,
    create_session_factory,
    init_database,
)
from notification_service.infrastructure.repositories import SqlAlchemyNotificationTaskRepository


def test_should_save_and_get_notification_task(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    task = create_task()

    repository.save(task)

    saved_task = repository.get("task_123")
    assert saved_task == task


def test_should_find_notification_task_by_idempotency_key(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    task = create_task()

    repository.save(task)

    saved_task = repository.find_by_idempotency_key("signup_evt_123")
    assert saved_task == task


def test_should_preserve_notification_task_details(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    next_attempt_at = datetime(2026, 7, 1, 12, 30, 0)
    task = NotificationTask(
        id="task_123",
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="PATCH",
            headers={"Authorization": "Bearer token"},
            body={"event_id": "evt_123", "items": [1, 2, 3]},
        ),
        status=TaskStatus.RETRYING,
        attempt_count=2,
        max_attempts=5,
        idempotency_key="signup_evt_123",
        last_error="HTTP 503",
        next_attempt_at=next_attempt_at,
    )

    repository.save(task)

    saved_task = repository.get("task_123")
    assert saved_task is not None
    assert saved_task.target_request.headers == {"Authorization": "Bearer token"}
    assert saved_task.target_request.body == {"event_id": "evt_123", "items": [1, 2, 3]}
    assert saved_task.status == TaskStatus.RETRYING
    assert saved_task.attempt_count == 2
    assert saved_task.max_attempts == 5
    assert saved_task.last_error == "HTTP 503"
    assert saved_task.next_attempt_at == next_attempt_at


def create_repository(tmp_path: Path) -> SqlAlchemyNotificationTaskRepository:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    engine = create_engine_from_url(database_url)
    init_database(engine)
    session_factory = create_session_factory(engine)
    return SqlAlchemyNotificationTaskRepository(session_factory)


def create_task() -> NotificationTask:
    return NotificationTask.create(
        task_id="task_123",
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"event_id": "evt_123"},
        ),
        idempotency_key="signup_evt_123",
    )
