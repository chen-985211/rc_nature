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
from notification_service.application.worker import NotificationDeliveryWorker
from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus


def test_should_deliver_due_tasks_in_one_worker_tick() -> None:
    now = datetime(2026, 7, 1, 12, 0, 0)
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher(
        [
            DispatchResult(status_code=204),
            DispatchResult(status_code=204),
        ]
    )
    clock = FakeClock([now, now, now, now, now])
    repository.save(create_task("pending_task"))
    repository.save(
        create_task("due_retrying_task").mark_retrying(
            error_message="HTTP 503",
            next_attempt_at=now - timedelta(seconds=1),
        )
    )
    repository.save(
        create_task("future_retrying_task").mark_retrying(
            error_message="HTTP 503",
            next_attempt_at=now + timedelta(minutes=1),
        )
    )
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )
    worker = NotificationDeliveryWorker(
        task_repository=repository,
        deliver_use_case=use_case,
        clock=clock,
        batch_size=10,
    )

    delivered_count = worker.tick()

    assert delivered_count == 2
    assert repository.get("pending_task").status == TaskStatus.SUCCEEDED  # type: ignore[union-attr]
    assert repository.get("due_retrying_task").status == TaskStatus.SUCCEEDED  # type: ignore[union-attr]
    assert repository.get("future_retrying_task").status == TaskStatus.RETRYING  # type: ignore[union-attr]


def test_should_recover_stale_delivering_task_in_one_worker_tick() -> None:
    now = datetime(2026, 7, 1, 12, 10, 0)
    repository = FakeNotificationTaskRepository()
    attempt_repository = FakeDeliveryAttemptRepository()
    dispatcher = FakeNotificationDispatcher([DispatchResult(status_code=204)])
    clock = FakeClock([now, now, now])
    repository.save(
        create_task("stale_delivering_task").mark_delivering(
            started_at=now - timedelta(minutes=10),
            lock_timeout=timedelta(minutes=5),
        )
    )
    use_case = DeliverNotificationTaskUseCase(
        task_repository=repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )
    worker = NotificationDeliveryWorker(
        task_repository=repository,
        deliver_use_case=use_case,
        clock=clock,
        batch_size=10,
    )

    delivered_count = worker.tick()

    saved_task = repository.get("stale_delivering_task")
    assert delivered_count == 1
    assert saved_task is not None
    assert saved_task.status == TaskStatus.SUCCEEDED


def create_task(task_id: str) -> NotificationTask:
    return NotificationTask.create(
        task_id=task_id,
        target_request=TargetRequest(
            url=f"https://vendor.example.com/{task_id}",
            method="POST",
            headers={},
            body={"task_id": task_id},
        ),
        idempotency_key=task_id,
    )
