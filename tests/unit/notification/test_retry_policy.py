from datetime import datetime, timedelta

from notification_service.application.dto import DispatchResult
from notification_service.application.retry_policy import RetryPolicy


def test_should_treat_2xx_as_success() -> None:
    policy = RetryPolicy()

    assert policy.is_success(DispatchResult(status_code=200)) is True
    assert policy.is_success(DispatchResult(status_code=204)) is True


def test_should_retry_network_error_and_429_or_5xx() -> None:
    policy = RetryPolicy()

    assert policy.is_retryable_failure(DispatchResult(error_message="timeout")) is True
    assert policy.is_retryable_failure(DispatchResult(status_code=429)) is True
    assert policy.is_retryable_failure(DispatchResult(status_code=503)) is True


def test_should_not_retry_most_4xx() -> None:
    policy = RetryPolicy()

    assert policy.is_retryable_failure(DispatchResult(status_code=400)) is False
    assert policy.is_retryable_failure(DispatchResult(status_code=404)) is False


def test_should_calculate_backoff_by_attempt_number() -> None:
    policy = RetryPolicy()
    now = datetime(2026, 7, 1, 12, 0, 0)

    assert policy.next_attempt_at(attempt_no=1, now=now) == now + timedelta(minutes=1)
    assert policy.next_attempt_at(attempt_no=2, now=now) == now + timedelta(minutes=5)
    assert policy.next_attempt_at(attempt_no=3, now=now) == now + timedelta(minutes=15)
    assert policy.next_attempt_at(attempt_no=4, now=now) == now + timedelta(hours=1)
    assert policy.next_attempt_at(attempt_no=99, now=now) == now + timedelta(hours=1)
