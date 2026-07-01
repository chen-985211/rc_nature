from datetime import datetime

from tests.support.fakes import FakeDeliveryAttemptRepository, FakeNotificationTaskRepository

from notification_service.application.use_cases import GetDeliveryAttemptsUseCase
from notification_service.domain.models import DeliveryAttempt, NotificationTask, TargetRequest


def test_should_return_none_when_task_is_missing() -> None:
    task_repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    use_case = GetDeliveryAttemptsUseCase(
        task_repository=task_repository,
        attempt_repository=attempt_repository,
    )

    result = use_case.execute("missing_task")

    assert result is None


def test_should_return_empty_attempts_for_task_without_attempts() -> None:
    task_repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    task_repository.save(create_task())
    use_case = GetDeliveryAttemptsUseCase(
        task_repository=task_repository,
        attempt_repository=attempt_repository,
    )

    result = use_case.execute("task_123")

    assert result is not None
    assert result.task_id == "task_123"
    assert result.attempts == []


def test_should_return_attempts_in_attempt_number_order() -> None:
    task_repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    task_repository.save(create_task())
    attempt_repository.save(
        create_attempt(
            attempt_id="task_123_attempt_2",
            attempt_no=2,
            status_code=204,
            success=True,
            error_message=None,
        )
    )
    attempt_repository.save(
        create_attempt(
            attempt_id="task_123_attempt_1",
            attempt_no=1,
            status_code=503,
            success=False,
            error_message="HTTP 503",
        )
    )
    use_case = GetDeliveryAttemptsUseCase(
        task_repository=task_repository,
        attempt_repository=attempt_repository,
    )

    result = use_case.execute("task_123")

    assert result is not None
    assert [attempt.attempt_no for attempt in result.attempts] == [1, 2]
    assert result.attempts[0].attempt_id == "task_123_attempt_1"
    assert result.attempts[0].status_code == 503
    assert result.attempts[0].success is False
    assert result.attempts[0].error_message == "HTTP 503"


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


def create_attempt(
    *,
    attempt_id: str,
    attempt_no: int,
    status_code: int | None,
    success: bool,
    error_message: str | None,
) -> DeliveryAttempt:
    return DeliveryAttempt(
        id=attempt_id,
        task_id="task_123",
        attempt_no=attempt_no,
        started_at=datetime(2026, 7, 1, 12, 0, attempt_no),
        finished_at=datetime(2026, 7, 1, 12, 0, attempt_no + 1),
        status_code=status_code,
        success=success,
        error_message=error_message,
    )
