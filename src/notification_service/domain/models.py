from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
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
    delivery_lock_expires_at: datetime | None = None
    updated_at: datetime | None = field(default=None, compare=False)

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

    def is_deliverable(self, *, now: datetime) -> bool:
        if self.status == TaskStatus.PENDING:
            return True

        if self.status == TaskStatus.RETRYING:
            return self.next_attempt_at is not None and self.next_attempt_at <= now

        return (
            self.status == TaskStatus.DELIVERING
            and self.delivery_lock_expires_at is not None
            and self.delivery_lock_expires_at <= now
        )

    def mark_delivering(
        self,
        *,
        started_at: datetime,
        lock_timeout: timedelta,
    ) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.DELIVERING,
            attempt_count=self.attempt_count + 1,
            delivery_lock_expires_at=started_at + lock_timeout,
        )

    def mark_succeeded(self) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.SUCCEEDED,
            last_error=None,
            next_attempt_at=None,
            delivery_lock_expires_at=None,
        )

    def mark_failed(self, *, error_message: str) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.FAILED,
            last_error=error_message,
            next_attempt_at=None,
            delivery_lock_expires_at=None,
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
            attempt_count=(
                self.attempt_count
                if self.status == TaskStatus.DELIVERING
                else self.attempt_count + 1
            ),
            last_error=error_message,
            next_attempt_at=next_attempt_at,
            delivery_lock_expires_at=None,
        )

    def mark_dead_letter(self, *, error_message: str) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.DEAD_LETTER,
            last_error=error_message,
            next_attempt_at=None,
            delivery_lock_expires_at=None,
        )

    def can_request_manual_retry(self) -> bool:
        return self.status in {TaskStatus.FAILED, TaskStatus.DEAD_LETTER}

    def request_manual_retry(self, *, now: datetime) -> "NotificationTask":
        return replace(
            self,
            status=TaskStatus.RETRYING,
            next_attempt_at=now,
            delivery_lock_expires_at=None,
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
