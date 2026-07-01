from collections.abc import Iterable
from datetime import datetime

from notification_service.application.dto import DispatchResult
from notification_service.domain.models import (
    DeliveryAttempt,
    NotificationTask,
    TargetRequest,
    TaskStatus,
)


class FakeNotificationTaskRepository:
    def __init__(self) -> None:
        self._tasks_by_id: dict[str, NotificationTask] = {}
        self._task_ids_by_idempotency_key: dict[str, str] = {}

    def save(self, task: NotificationTask) -> None:
        self._tasks_by_id[task.id] = task
        if task.idempotency_key is not None:
            self._task_ids_by_idempotency_key[task.idempotency_key] = task.id

    def get(self, task_id: str) -> NotificationTask | None:
        return self._tasks_by_id.get(task_id)

    def find_by_idempotency_key(self, idempotency_key: str) -> NotificationTask | None:
        task_id = self._task_ids_by_idempotency_key.get(idempotency_key)
        if task_id is None:
            return None
        return self.get(task_id)

    def list_all(self) -> list[NotificationTask]:
        return list(self._tasks_by_id.values())

    def list_due_for_delivery(self, *, limit: int, now: datetime) -> list[NotificationTask]:
        due_tasks = [
            task
            for task in self._tasks_by_id.values()
            if task.status == TaskStatus.PENDING
            or (
                task.status == TaskStatus.RETRYING
                and task.next_attempt_at is not None
                and task.next_attempt_at <= now
            )
            or (
                task.status == TaskStatus.DELIVERING
                and task.delivery_lock_expires_at is not None
                and task.delivery_lock_expires_at <= now
            )
        ]
        return due_tasks[:limit]

    def list_dead_letter(self, *, limit: int) -> list[NotificationTask]:
        dead_letter_tasks = [
            task for task in self._tasks_by_id.values() if task.status == TaskStatus.DEAD_LETTER
        ]
        return sorted(
            dead_letter_tasks,
            key=lambda task: (task.updated_at or datetime.min, task.id),
            reverse=True,
        )[:limit]


class FakeDeliveryAttemptRepository:
    def __init__(self) -> None:
        self._attempts_by_task_id: dict[str, list[DeliveryAttempt]] = {}

    def save(self, attempt: DeliveryAttempt) -> None:
        self._attempts_by_task_id.setdefault(attempt.task_id, []).append(attempt)

    def list_by_task_id(self, task_id: str) -> list[DeliveryAttempt]:
        return self._attempts_by_task_id.get(task_id, [])


class FakeNotificationDispatcher:
    def __init__(self, results: Iterable[DispatchResult]) -> None:
        self._results = list(results)
        self.requests: list[TargetRequest] = []

    def dispatch(self, request: TargetRequest) -> DispatchResult:
        self.requests.append(request)
        return self._results.pop(0)


class FakeClock:
    def __init__(self, values: Iterable[datetime]) -> None:
        self._values = list(values)

    def now(self) -> datetime:
        if len(self._values) == 1:
            return self._values[0]
        return self._values.pop(0)


class FakeIdGenerator:
    def __init__(self, task_id: str) -> None:
        self._task_id = task_id

    def new_id(self) -> str:
        return self._task_id
