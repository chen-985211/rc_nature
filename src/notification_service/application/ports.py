from typing import Protocol

from notification_service.domain.models import NotificationTask


class NotificationTaskRepository(Protocol):
    def save(self, task: NotificationTask) -> None: ...

    def get(self, task_id: str) -> NotificationTask | None: ...

    def find_by_idempotency_key(self, idempotency_key: str) -> NotificationTask | None: ...


class IdGenerator(Protocol):
    def new_id(self) -> str: ...
