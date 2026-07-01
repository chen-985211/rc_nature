from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

type JsonValue = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]


class TaskStatus(StrEnum):
    PENDING = "pending"
    DELIVERING = "delivering"
    RETRYING = "retrying"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    DEAD_LETTER = "dead_letter"


@dataclass(frozen=True)
class TargetRequest:
    url: str
    method: str
    headers: dict[str, str]
    body: JsonValue


@dataclass(frozen=True)
class NotificationTask:
    id: str
    target_request: TargetRequest
    status: TaskStatus
    attempt_count: int
    max_attempts: int
    idempotency_key: str | None
    last_error: str | None = None
    next_attempt_at: datetime | None = None

    @classmethod
    def create(
        cls,
        *,
        task_id: str,
        target_request: TargetRequest,
        idempotency_key: str | None,
        max_attempts: int = 5,
    ) -> "NotificationTask":
        return cls(
            id=task_id,
            target_request=target_request,
            status=TaskStatus.PENDING,
            attempt_count=0,
            max_attempts=max_attempts,
            idempotency_key=idempotency_key,
        )

    def is_deliverable(self) -> bool:
        return self.status in {TaskStatus.PENDING, TaskStatus.RETRYING}

    def mark_delivering(self) -> "NotificationTask":
        return replace(self, status=TaskStatus.DELIVERING)

    def mark_succeeded(self) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.SUCCEEDED,
            attempt_count=self.attempt_count + 1,
            last_error=None,
            next_attempt_at=None,
        )

    def mark_failed(self, *, error_message: str) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.FAILED,
            attempt_count=self.attempt_count + 1,
            last_error=error_message,
            next_attempt_at=None,
        )

    def mark_retrying(
        self,
        *,
        error_message: str,
        next_attempt_at: datetime,
    ) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.RETRYING,
            attempt_count=self.attempt_count + 1,
            last_error=error_message,
            next_attempt_at=next_attempt_at,
        )

    def mark_dead_letter(self, *, error_message: str) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.DEAD_LETTER,
            attempt_count=self.attempt_count + 1,
            last_error=error_message,
            next_attempt_at=None,
        )


@dataclass(frozen=True)
class DeliveryAttempt:
    id: str
    task_id: str
    attempt_no: int
    started_at: datetime
    finished_at: datetime | None
    status_code: int | None
    success: bool
    error_message: str | None
