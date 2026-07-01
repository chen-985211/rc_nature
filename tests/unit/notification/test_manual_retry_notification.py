from datetime import datetime

import pytest
from tests.support.fakes import FakeClock, FakeNotificationTaskRepository

from notification_service.application.use_cases import (
    ManualRetryNotificationUseCase,
    NotificationCannotBeRetriedError,
)
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_return_none_when_task_is_missing() -> None:
    repository = FakeNotificationTaskRepository()
    clock = FakeClock([datetime(2026, 7, 1, 12, 0, 0)])
    use_case = ManualRetryNotificationUseCase(repository=repository, clock=clock)

    result = use_case.execute("missing_task")

    assert result is None


@pytest.mark.parametrize("status", [TaskStatus.FAILED, TaskStatus.DEAD_LETTER])
def test_should_request_manual_retry_for_terminal_failure(status: TaskStatus) -> None:
    repository = FakeNotificationTaskRepository()
    now = datetime(2026, 7, 1, 12, 10, 0)
    repository.save(create_task(status=status))
    use_case = ManualRetryNotificationUseCase(
        repository=repository,
        clock=FakeClock([now]),
    )

    result = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    assert result is not None
    assert result.task_id == "task_123"
    assert result.status == TaskStatus.RETRYING
    assert result.next_attempt_at == now
    assert saved_task is not None
    assert saved_task.status == TaskStatus.RETRYING
    assert saved_task.attempt_count == 5
    assert saved_task.next_attempt_at == now
    assert saved_task.last_error == "HTTP 503"


@pytest.mark.parametrize(
    "status",
    [
        TaskStatus.PENDING,
        TaskStatus.DELIVERING,
        TaskStatus.RETRYING,
        TaskStatus.SUCCEEDED,
    ],
)
def test_should_reject_manual_retry_for_non_terminal_failure(status: TaskStatus) -> None:
    repository = FakeNotificationTaskRepository()
    repository.save(create_task(status=status))
    use_case = ManualRetryNotificationUseCase(
        repository=repository,
        clock=FakeClock([datetime(2026, 7, 1, 12, 10, 0)]),
    )

    with pytest.raises(NotificationCannotBeRetriedError):
        use_case.execute("task_123")


def create_task(*, status: TaskStatus) -> NotificationTask:
    return NotificationTask(
        id="task_123",
        target_request=TargetRequest(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={},
            body={"event_id": "evt_123"},
        ),
        status=status,
        attempt_count=5,
        max_attempts=5,
        idempotency_key="signup_evt_123",
        last_error="HTTP 503",
    )
