from tests.support.fakes import FakeIdGenerator, FakeNotificationTaskRepository

from notification_service.application.dto import SubmitNotificationCommand
from notification_service.application.use_cases import SubmitNotificationUseCase
from notification_service.domain.models import TaskStatus


def test_should_submit_notification_and_return_pending_task() -> None:
    repository = FakeNotificationTaskRepository()
    use_case = SubmitNotificationUseCase(
        repository=repository,
        id_generator=FakeIdGenerator("task_123"),
    )

    result = use_case.execute(
        SubmitNotificationCommand(
            url="https://vendor.example.com/callback",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"event_id": "evt_123"},
            idempotency_key="signup_evt_123",
            max_attempts=5,
        )
    )

    saved_task = repository.get("task_123")
    assert result.task_id == "task_123"
    assert result.status == TaskStatus.PENDING
    assert saved_task is not None
    assert saved_task.target_request.url == "https://vendor.example.com/callback"


def test_should_return_existing_task_for_same_idempotency_key() -> None:
    repository = FakeNotificationTaskRepository()
    use_case = SubmitNotificationUseCase(
        repository=repository,
        id_generator=FakeIdGenerator("task_123"),
    )
    command = SubmitNotificationCommand(
        url="https://vendor.example.com/callback",
        method="POST",
        headers={},
        body={"event_id": "evt_123"},
        idempotency_key="signup_evt_123",
        max_attempts=5,
    )

    first_result = use_case.execute(command)
    second_result = use_case.execute(command)

    assert first_result.task_id == "task_123"
    assert second_result.task_id == "task_123"
    assert len(repository.list_all()) == 1
