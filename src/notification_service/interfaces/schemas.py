from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

from notification_service.domain.models import JsonValue

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


class SubmitNotificationRequest(BaseModel):
    url: str
    method: HttpMethod
    headers: dict[str, str] = Field(default_factory=dict)
    body: JsonValue = None
    idempotency_key: str | None = None
    max_attempts: Annotated[int, Field(ge=1, le=10)] = 5

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        parsed_url = urlparse(value)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError("url must be an absolute HTTP(S) URL")
        return value


class SubmitNotificationResponse(BaseModel):
    task_id: str
    status: str


class NotificationStatusResponse(BaseModel):
    task_id: str
    status: str
    attempt_count: int
    max_attempts: int
    last_error: str | None
    next_attempt_at: datetime | None


class DeliveryAttemptResponse(BaseModel):
    attempt_id: str
    attempt_no: int
    started_at: datetime
    finished_at: datetime | None
    status_code: int | None
    success: bool
    error_message: str | None


class DeliveryAttemptsResponse(BaseModel):
    task_id: str
    attempts: list[DeliveryAttemptResponse]


class DeadLetterTaskResponse(BaseModel):
    task_id: str
    status: str
    url: str
    method: str
    attempt_count: int
    max_attempts: int
    last_error: str | None
    updated_at: datetime | None


class DeadLetterTasksResponse(BaseModel):
    items: list[DeadLetterTaskResponse]


class ManualRetryNotificationResponse(BaseModel):
    task_id: str
    status: str
    next_attempt_at: datetime
