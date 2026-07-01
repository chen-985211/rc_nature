import logging
from datetime import datetime

from tests.support.fakes import (
    FakeClock,
    FakeDeliveryAttemptRepository,
    FakeIdGenerator,
    FakeNotificationDispatcher,
    FakeNotificationTaskRepository,
)

from notification_service.application.dto import DispatchResult, SubmitNotificationCommand
from notification_service.application.retry_policy import RetryPolicy
from notification_service.application.use_cases import (
    DeliverNotificationTaskUseCase,
    ManualRetryNotificationUseCase,
    SubmitNotificationUseCase,
)
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_log_notification_submission(caplog) -> None:  # type: ignore[no-untyped-def]
    repository = FakeNotificationTaskRepository()
    use_case = SubmitNotificationUseCase(
        repository=repository,
        id_generator=FakeIdGenerator("task_123"),
    )

    with caplog.at_level(logging.INFO):
        use_case.execute(
            SubmitNotificationCommand(
                url="https://vendor.example.com/callback",
                method="POST",
                headers={},
                body={"event_id": "evt_123"},
                idempotency_key="signup_evt_123",
                max_attempts=5,
            )
        )

    record = find_record(caplog.records, "notification.submitted")
    assert record.task_id == "task_123"
    assert record.status == "pending"


def test_should_log_delivery_success_and_retrying(caplog) -> None:  # type: ignore[no-untyped-def]
    success_repository = FakeNotificationTaskRepository()
    success_repository.save(create_task("success_task"))
    success_use_case = DeliverNotificationTaskUseCase(
        task_repository=success_repository,
        attempt_repository=FakeDeliveryAttemptRepository(),
        dispatcher=FakeNotificationDispatcher([DispatchResult(status_code=204)]),
        retry_policy=RetryPolicy(),
        clock=FakeClock(
            [
                datetime(2026, 7, 1, 12, 0, 0),
                datetime(2026, 7, 1, 12, 0, 1),
            ]
        ),
    )
    retry_repository = FakeNotificationTaskRepository()
    retry_repository.save(create_task("retry_task"))
    retry_use_case = DeliverNotificationTaskUseCase(
        task_repository=retry_repository,
        attempt_repository=FakeDeliveryAttemptRepository(),
        dispatcher=FakeNotificationDispatcher([DispatchResult(status_code=503)]),
        retry_policy=RetryPolicy(),
        clock=FakeClock(
            [
                datetime(2026, 7, 1, 12, 0, 0),
                datetime(2026, 7, 1, 12, 0, 1),
            ]
        ),
    )

    with caplog.at_level(logging.INFO):
        success_use_case.execute("success_task")
        retry_use_case.execute("retry_task")

    success_record = find_record(caplog.records, "notification.delivery.succeeded")
    retry_record = find_record(caplog.records, "notification.delivery.retrying")
    assert success_record.task_id == "success_task"
    assert success_record.status_code == 204
    assert retry_record.task_id == "retry_task"
    assert retry_record.error_message == "HTTP 503"


def test_should_log_manual_retry(caplog) -> None:  # type: ignore[no-untyped-def]
    repository = FakeNotificationTaskRepository()
    repository.save(create_task("task_123", status=TaskStatus.DEAD_LETTER))
    use_case = ManualRetryNotificationUseCase(
        repository=repository,
        clock=FakeClock([datetime(2026, 7, 1, 12, 10, 0)]),
    )

    with caplog.at_level(logging.INFO):
        use_case.execute("task_123")

    record = find_record(caplog.records, "notification.manual_retry.requested")
    assert record.task_id == "task_123"
    assert record.status == "retrying"


def create_task(
    task_id: str,
    *,
    status: TaskStatus = TaskStatus.PENDING,
) -> NotificationTask:
    return NotificationTask(
        id=task_id,
        target_request=TargetRequest(
            url=f"https://vendor.example.com/{task_id}",
            method="POST",
            headers={},
            body={"task_id": task_id},
        ),
        status=status,
        attempt_count=0 if status == TaskStatus.PENDING else 5,
        max_attempts=5,
        idempotency_key=task_id,
        last_error="HTTP 503" if status == TaskStatus.DEAD_LETTER else None,
    )


def find_record(records: list[logging.LogRecord], event: str) -> logging.LogRecord:
    for record in records:
        if getattr(record, "event", None) == event:
            return record
    raise AssertionError(f"Missing log event: {event}")
