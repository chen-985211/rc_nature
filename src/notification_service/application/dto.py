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
