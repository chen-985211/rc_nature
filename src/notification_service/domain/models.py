from dataclasses import dataclass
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
