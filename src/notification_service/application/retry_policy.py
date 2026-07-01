from datetime import datetime, timedelta

from notification_service.application.dto import DispatchResult


class RetryPolicy:
    def __init__(
        self,
        *,
        backoff_schedule: tuple[timedelta, ...] | None = None,
    ) -> None:
        self._backoff_schedule = backoff_schedule or (
            timedelta(minutes=1),
            timedelta(minutes=5),
            timedelta(minutes=15),
            timedelta(hours=1),
        )

    def is_success(self, result: DispatchResult) -> bool:
        return result.status_code is not None and 200 <= result.status_code <= 299

    def is_retryable_failure(self, result: DispatchResult) -> bool:
        if self.is_success(result):
            return False

        if result.status_code is None:
            return True

        return result.status_code == 429 or result.status_code >= 500

    def next_attempt_at(self, *, attempt_no: int, now: datetime) -> datetime:
        schedule_index = max(0, min(attempt_no - 1, len(self._backoff_schedule) - 1))
        return now + self._backoff_schedule[schedule_index]
