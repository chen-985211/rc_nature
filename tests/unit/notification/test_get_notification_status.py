from tests.support.fakes import FakeNotificationTaskRepository

from notification_service.application.use_cases import GetNotificationStatusUseCase
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_return_notification_status_for_existing_task() -> None:
    repository = FakeNotificationTaskRepository()
    task = create_task()
    repository.save(task)
    use_case = GetNotificationStatusUseCase(repository=repository)

    result = use_case.execute("task_123")

    assert result is not None
    assert result.task_id == "task_123"
    assert result.status == TaskStatus.PENDING
    assert result.attempt_count == 0
    assert result.max_attempts == 5
    assert result.last_error is None
    assert result.next_attempt_at is None


def test_should_return_none_for_missing_task() -> None:
    repository = FakeNotificationTaskRepository()
    use_case = GetNotificationStatusUseCase(repository=repository)

    result = use_case.execute("missing_task")

    assert result is None


def test_should_not_change_task_when_querying_status() -> None:
    repository = FakeNotificationTaskRepository()
    task = create_task()
    repository.save(task)
    use_case = GetNotificationStatusUseCase(repository=repository)

    _ = use_case.execute("task_123")

    saved_task = repository.get("task_123")
    assert saved_task == task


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
