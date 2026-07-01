from datetime import datetime, timedelta
from pathlib import Path

from notification_service.domain.models import (
    DeliveryAttempt,
    NotificationTask,
    TargetRequest,
    TaskStatus,
)
from notification_service.infrastructure.database import (
    create_engine_from_url,
    create_session_factory,
    init_database,
)
from notification_service.infrastructure.repositories import (
    SqlAlchemyDeliveryAttemptRepository,
    SqlAlchemyNotificationTaskRepository,
)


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


def test_should_list_tasks_due_for_delivery(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    now = datetime(2026, 7, 1, 12, 0, 0)
    pending_task = create_task(task_id="pending_task", idempotency_key="pending")
    due_retrying_task = create_task(
        task_id="due_retrying_task", idempotency_key="due"
    ).mark_retrying(
        error_message="HTTP 503",
        next_attempt_at=now - timedelta(seconds=1),
    )
    future_retrying_task = create_task(
        task_id="future_retrying_task",
        idempotency_key="future",
    ).mark_retrying(
        error_message="HTTP 503",
        next_attempt_at=now + timedelta(minutes=1),
    )
    succeeded_task = create_task(
        task_id="succeeded_task",
        idempotency_key="succeeded",
    ).mark_succeeded()
    repository.save(pending_task)
    repository.save(due_retrying_task)
    repository.save(future_retrying_task)
    repository.save(succeeded_task)

    due_tasks = repository.list_due_for_delivery(limit=10, now=now)

    assert [task.id for task in due_tasks] == ["pending_task", "due_retrying_task"]


def test_should_limit_due_delivery_tasks(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    now = datetime(2026, 7, 1, 12, 0, 0)
    repository.save(create_task(task_id="task_1", idempotency_key="task_1"))
    repository.save(create_task(task_id="task_2", idempotency_key="task_2"))

    due_tasks = repository.list_due_for_delivery(limit=1, now=now)

    assert [task.id for task in due_tasks] == ["task_1"]


def test_should_list_stale_delivering_task_due_for_delivery(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    now = datetime(2026, 7, 1, 12, 10, 0)
    stale_delivering_task = create_task(
        task_id="stale_delivering_task",
        idempotency_key="stale",
    ).mark_delivering(
        started_at=now - timedelta(minutes=10),
        lock_timeout=timedelta(minutes=5),
    )
    active_delivering_task = create_task(
        task_id="active_delivering_task",
        idempotency_key="active",
    ).mark_delivering(
        started_at=now,
        lock_timeout=timedelta(minutes=5),
    )
    repository.save(stale_delivering_task)
    repository.save(active_delivering_task)

    due_tasks = repository.list_due_for_delivery(limit=10, now=now)

    assert [task.id for task in due_tasks] == ["stale_delivering_task"]


def test_should_list_dead_letter_tasks_by_most_recent_update(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    older_dead_letter_task = create_task(
        task_id="older_dead_letter_task",
        idempotency_key="older",
    ).mark_dead_letter(error_message="HTTP 503")
    newer_dead_letter_task = create_task(
        task_id="newer_dead_letter_task",
        idempotency_key="newer",
    ).mark_dead_letter(error_message="HTTP 503")
    failed_task = create_task(
        task_id="failed_task",
        idempotency_key="failed",
    ).mark_failed(error_message="HTTP 400")
    repository.save(older_dead_letter_task)
    repository.save(newer_dead_letter_task)
    repository.save(failed_task)
    repository.save(older_dead_letter_task)

    dead_letter_tasks = repository.list_dead_letter(limit=10)

    assert [task.id for task in dead_letter_tasks] == [
        "older_dead_letter_task",
        "newer_dead_letter_task",
    ]


def test_should_save_and_list_delivery_attempts(tmp_path: Path) -> None:
    _, attempt_repository = create_repositories(tmp_path)
    started_at = datetime(2026, 7, 1, 12, 0, 0)
    finished_at = datetime(2026, 7, 1, 12, 0, 1)
    attempt = DeliveryAttempt(
        id="task_123_attempt_1",
        task_id="task_123",
        attempt_no=1,
        started_at=started_at,
        finished_at=finished_at,
        status_code=503,
        success=False,
        error_message="HTTP 503",
    )

    attempt_repository.save(attempt)

    saved_attempts = attempt_repository.list_by_task_id("task_123")
    assert saved_attempts == [attempt]


def create_repository(tmp_path: Path) -> SqlAlchemyNotificationTaskRepository:
    repository, _ = create_repositories(tmp_path)
    return repository


def create_repositories(
    tmp_path: Path,
) -> tuple[SqlAlchemyNotificationTaskRepository, SqlAlchemyDeliveryAttemptRepository]:
    database_url = f"sqlite:///{tmp_path / 'notification_service.db'}"
    engine = create_engine_from_url(database_url)
    init_database(engine)
    session_factory = create_session_factory(engine)
    return (
        SqlAlchemyNotificationTaskRepository(session_factory),
        SqlAlchemyDeliveryAttemptRepository(session_factory),
    )


def create_task(
    *,
    task_id: str = "task_123",
    idempotency_key: str = "signup_evt_123",
) -> NotificationTask:
    return NotificationTask.create(
        task_id=task_id,
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"event_id": "evt_123"},
        ),
        idempotency_key=idempotency_key,
    )
