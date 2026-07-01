from dataclasses import dataclass
from datetime import datetime

from notification_service.domain.models import JsonValue, TaskStatus


@dataclass(frozen=True)
class SubmitNotificationCommand:
    url: str
    method: str
    headers: dict[str, str]
    body: JsonValue
    idempotency_key: str | None
    max_attempts: int


@dataclass(frozen=True)
class SubmitNotificationResult:
    task_id: str
    status: TaskStatus


@dataclass(frozen=True)
class GetNotificationStatusResult:
    task_id: str
    status: TaskStatus
    attempt_count: int
    max_attempts: int
    last_error: str | None
    next_attempt_at: datetime | None


@dataclass(frozen=True)
class DispatchResult:
    status_code: int | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class DeliverNotificationTaskResult:
    task_id: str
    status: TaskStatus
    attempt_count: int
    last_error: str | None
    next_attempt_at: datetime | None


@dataclass(frozen=True)
class DeliveryAttemptResult:
    attempt_id: str
    attempt_no: int
    started_at: datetime
    finished_at: datetime | None
    status_code: int | None
    success: bool
    error_message: str | None


@dataclass(frozen=True)
class GetDeliveryAttemptsResult:
    task_id: str
    attempts: list[DeliveryAttemptResult]


@dataclass(frozen=True)
class DeadLetterTaskResult:
    task_id: str
    url: str
    method: str
    attempt_count: int
    max_attempts: int
    last_error: str | None
    updated_at: datetime | None
    status: TaskStatus


@dataclass(frozen=True)
class ListDeadLetterTasksResult:
    items: list[DeadLetterTaskResult]


@dataclass(frozen=True)
class ManualRetryNotificationResult:
    task_id: str
    status: TaskStatus
    next_attempt_at: datetime
