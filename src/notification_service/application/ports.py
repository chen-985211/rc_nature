from datetime import datetime
from typing import Protocol

from notification_service.application.dto import DispatchResult
from notification_service.domain.models import DeliveryAttempt, NotificationTask, TargetRequest


class NotificationTaskRepository(Protocol):
    def save(self, task: NotificationTask) -> None: ...

    def get(self, task_id: str) -> NotificationTask | None: ...

    def find_by_idempotency_key(self, idempotency_key: str) -> NotificationTask | None: ...

    def list_due_for_delivery(self, *, limit: int, now: datetime) -> list[NotificationTask]: ...

    def list_dead_letter(self, *, limit: int) -> list[NotificationTask]: ...


class DeliveryAttemptRepository(Protocol):
    def save(self, attempt: DeliveryAttempt) -> None: ...

    def list_by_task_id(self, task_id: str) -> list[DeliveryAttempt]: ...


class IdGenerator(Protocol):
    def new_id(self) -> str: ...


class NotificationDispatcher(Protocol):
    def dispatch(self, request: TargetRequest) -> DispatchResult: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
