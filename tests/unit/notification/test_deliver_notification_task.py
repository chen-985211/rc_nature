from datetime import datetime, timedelta

from tests.support.fakes import (
    FakeClock,
    FakeDeliveryAttemptRepository,
    FakeNotificationDispatcher,
    FakeNotificationTaskRepository,
)

from notification_service.application.dto import DispatchResult
from notification_service.application.retry_policy import RetryPolicy
from notification_service.application.use_cases import DeliverNotificationTaskUseCase
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_mark_task_succeeded_after_successful_delivery() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=204)])
    clock = FakeClock(
        [
            datetime(2026, 7, 1, 12, 0, 0),
            datetime(2026, 7, 1, 12, 0, 1),
        ]
    )
    repository.save(create_task())
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    attempts = attempt_repository.list_by_task_id("task_123")
    assert result is not None
    assert result.status == TaskStatus.SUCCEEDED
    assert saved_task is not None
    assert saved_task.status == TaskStatus.SUCCEEDED
    assert saved_task.attempt_count == 1
    assert saved_task.last_error is None
    assert saved_task.next_attempt_at is None
    assert len(attempts) == 1
    assert attempts[0].id == "task_123_attempt_1"
    assert attempts[0].attempt_no == 1
    assert attempts[0].status_code == 204
    assert attempts[0].success is True
    assert dispatcher.requests[0].url == "https://vendor.example.com/callback"


def test_should_schedule_retry_for_retryable_http_failure() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=503)])
    finished_at = datetime(2026, 7, 1, 12, 0, 1)
    clock = FakeClock([datetime(2026, 7, 1, 12, 0, 0), finished_at])
    repository.save(create_task(max_attempts=3))
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    attempts = attempt_repository.list_by_task_id("task_123")
    assert result is not None
    assert result.status == TaskStatus.RETRYING
    assert saved_task is not None
    assert saved_task.status == TaskStatus.RETRYING
    assert saved_task.attempt_count == 1
    assert saved_task.last_error == "HTTP 503"
    assert saved_task.next_attempt_at == finished_at + timedelta(minutes=1)
    assert attempts[0].success is False
    assert attempts[0].error_message == "HTTP 503"


def test_should_dead_letter_retryable_failure_after_max_attempts() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=503)])
    clock = FakeClock(
        [
            datetime(2026, 7, 1, 12, 0, 0),
            datetime(2026, 7, 1, 12, 0, 1),
        ]
    )
    repository.save(
        create_task(max_attempts=2).mark_retrying(
            error_message="HTTP 503",
            next_attempt_at=datetime(2026, 7, 1, 11, 59, 0),
        )
    )
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    assert result is not None
    assert result.status == TaskStatus.DEAD_LETTER
    assert saved_task is not None
    assert saved_task.status == TaskStatus.DEAD_LETTER
    assert saved_task.attempt_count == 2
    assert saved_task.last_error == "HTTP 503"
    assert saved_task.next_attempt_at is None


def test_should_fail_for_non_retryable_client_error() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=400)])
    clock = FakeClock(
        [
            datetime(2026, 7, 1, 12, 0, 0),
            datetime(2026, 7, 1, 12, 0, 1),
        ]
    )
    repository.save(create_task())
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    assert result is not None
    assert result.status == TaskStatus.FAILED
    assert saved_task is not None
    assert saved_task.status == TaskStatus.FAILED
    assert saved_task.attempt_count == 1
    assert saved_task.last_error == "HTTP 400"
    assert saved_task.next_attempt_at is None


def test_should_ignore_task_that_is_not_deliverable() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=204)])
    clock = FakeClock([datetime(2026, 7, 1, 12, 0, 0)])
    repository.save(create_task().mark_succeeded())
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )

    result = use_case.execute("task_123")

    assert result is None
    assert dispatcher.requests == []
    assert attempt_repository.list_by_task_id("task_123") == []


def test_should_ignore_retrying_task_before_next_attempt_at() -> None:
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=204)])
    now = datetime(2026, 7, 1, 12, 0, 0)
    repository.save(
        create_task().mark_retrying(
            error_message="HTTP 503",
            next_attempt_at=now + timedelta(minutes=5),
        )
    )
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=FakeClock([now]),
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    assert result is None
    assert saved_task is not None
    assert saved_task.status == TaskStatus.RETRYING
    assert dispatcher.requests == []
    assert attempt_repository.list_by_task_id("task_123") == []


def create_task(*, max_attempts: int = 5) -> NotificationTask:
    return NotificationTask.create(
        task_id="task_123",
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"event_id": "evt_123"},
        ),
        idempotency_key="signup_evt_123",
        max_attempts=max_attempts,
    )
