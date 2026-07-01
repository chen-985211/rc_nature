from notification_service.domain.models import NotificationTask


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


class FakeIdGenerator:
    def __init__(self, task_id: str) -> None:
        self._task_id = task_id

    def new_id(self) -> str:
        return self._task_id
