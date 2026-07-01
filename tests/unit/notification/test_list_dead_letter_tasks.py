from datetime import datetime

from tests.support.fakes import FakeNotificationTaskRepository

from notification_service.application.use_cases import ListDeadLetterTasksUseCase
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_list_only_dead_letter_tasks_with_limit() -> None:
    repository = FakeNotificationTaskRepository()
    repository.save(
        create_task(
            "dead_1",
            TaskStatus.DEAD_LETTER,
            updated_at=datetime(2026, 7, 1, 12, 0, 0),
        )
    )
    repository.save(create_task("failed_1", TaskStatus.FAILED))
    repository.save(
        create_task(
            "dead_2",
            TaskStatus.DEAD_LETTER,
            updated_at=datetime(2026, 7, 1, 12, 5, 0),
        )
    )
    use_case = ListDeadLetterTasksUseCase(repository=repository)

    result = use_case.execute(limit=1)

    assert len(result.items) == 1
    assert result.items[0].task_id == "dead_2"
    assert result.items[0].status == TaskStatus.DEAD_LETTER


def create_task(
    task_id: str,
    status: TaskStatus,
    *,
    updated_at: datetime = datetime(2026, 7, 1, 12, 0, 0),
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
        attempt_count=5,
        max_attempts=5,
        idempotency_key=task_id,
        last_error="HTTP 503",
        updated_at=updated_at,
    )
