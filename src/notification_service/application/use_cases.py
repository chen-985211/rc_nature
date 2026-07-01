import logging
from datetime import datetime, timedelta

from notification_service.application.dto import (
    DeadLetterTaskResult,
    DeliverNotificationTaskResult,
    DeliveryAttemptResult,
    DispatchResult,
    GetDeliveryAttemptsResult,
    GetNotificationStatusResult,
    ListDeadLetterTasksResult,
    ManualRetryNotificationResult,
    SubmitNotificationCommand,
    SubmitNotificationResult,
)
from notification_service.application.ports import (
    Clock,
    DeliveryAttemptRepository,
    IdGenerator,
    NotificationDispatcher,
    NotificationTaskRepository,
)
from notification_service.application.retry_policy import RetryPolicy
from notification_service.domain.models import DeliveryAttempt, NotificationTask, TargetRequest

logger = logging.getLogger(__name__)


class SubmitNotificationUseCase:
    def __init__(
        self,
        *,
        repository: NotificationTaskRepository,
        id_generator: IdGenerator,
    ) -> None:
        self._repository = repository
        self._id_generator = id_generator

    def execute(self, command: SubmitNotificationCommand) -> SubmitNotificationResult:
        if command.idempotency_key is not None:
            existing_task = self._repository.find_by_idempotency_key(command.idempotency_key)
            if existing_task is not None:
                return SubmitNotificationResult(
                    task_id=existing_task.id,
                    status=existing_task.status,
                )

        task = NotificationTask.create(
            task_id=self._id_generator.new_id(),
            target_request=TargetRequest(
                url=command.url,
                method=command.method,
                headers=command.headers,
                body=command.body,
            ),
            idempotency_key=command.idempotency_key,
            max_attempts=command.max_attempts,
        )
        self._repository.save(task)
        logger.info(
            "notification.submitted",
            extra={
                "event": "notification.submitted",
                "task_id": task.id,
                "status": task.status.value,
                "attempt_count": task.attempt_count,
                "max_attempts": task.max_attempts,
            },
        )
        return SubmitNotificationResult(task_id=task.id, status=task.status)


class GetNotificationStatusUseCase:
    def __init__(self, *, repository: NotificationTaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: str) -> GetNotificationStatusResult | None:
        task = self._repository.get(task_id)
        if task is None:
            return None

        return GetNotificationStatusResult(
            task_id=task.id,
            status=task.status,
            attempt_count=task.attempt_count,
            max_attempts=task.max_attempts,
            last_error=task.last_error,
            next_attempt_at=task.next_attempt_at,
        )


class DeliverNotificationTaskUseCase:
    DELIVERY_LOCK_TIMEOUT = timedelta(minutes=5)

    def __init__(
        self,
        *,
        task_repository: NotificationTaskRepository,
        attempt_repository: DeliveryAttemptRepository,
        dispatcher: NotificationDispatcher,
        retry_policy: RetryPolicy,
        clock: Clock,
    ) -> None:
        self._task_repository = task_repository
        self._attempt_repository = attempt_repository
        self._dispatcher = dispatcher
        self._retry_policy = retry_policy
        self._clock = clock

    def execute(self, task_id: str) -> DeliverNotificationTaskResult | None:
        task = self._task_repository.get(task_id)
        started_at = self._clock.now()
        if task is None or not task.is_deliverable(now=started_at):
            return None

        delivering_task = task.mark_delivering(
            started_at=started_at,
            lock_timeout=self.DELIVERY_LOCK_TIMEOUT,
        )
        self._task_repository.save(delivering_task)

        attempt_no = delivering_task.attempt_count
        dispatch_result = self._dispatcher.dispatch(task.target_request)
        finished_at = self._clock.now()
        error_message = self._error_message(dispatch_result)
        attempt = DeliveryAttempt(
            id=self._attempt_id(task_id=task.id, attempt_no=attempt_no),
            task_id=task.id,
            attempt_no=attempt_no,
            started_at=started_at,
            finished_at=finished_at,
            status_code=dispatch_result.status_code,
            success=self._retry_policy.is_success(dispatch_result),
            error_message=error_message,
        )
        self._attempt_repository.save(attempt)

        updated_task = self._complete_delivery_attempt(
            delivering_task=delivering_task,
            attempt_no=attempt_no,
            dispatch_result=dispatch_result,
            error_message=error_message,
            finished_at=finished_at,
        )
        self._task_repository.save(updated_task)
        self._log_delivery_result(
            task=updated_task,
            dispatch_result=dispatch_result,
            error_message=error_message,
        )

        return DeliverNotificationTaskResult(
            task_id=updated_task.id,
            status=updated_task.status,
            attempt_count=updated_task.attempt_count,
            last_error=updated_task.last_error,
            next_attempt_at=updated_task.next_attempt_at,
        )

    def _complete_delivery_attempt(
        self,
        *,
        delivering_task: NotificationTask,
        attempt_no: int,
        dispatch_result: DispatchResult,
        error_message: str | None,
        finished_at: datetime,
    ) -> NotificationTask:
        if self._retry_policy.is_success(dispatch_result):
            return delivering_task.mark_succeeded()

        resolved_error_message = error_message or "Unknown delivery failure"
        if not self._retry_policy.is_retryable_failure(dispatch_result):
            return delivering_task.mark_failed(error_message=resolved_error_message)

        if attempt_no >= delivering_task.max_attempts:
            return delivering_task.mark_dead_letter(error_message=resolved_error_message)

        next_attempt_at = self._retry_policy.next_attempt_at(
            attempt_no=attempt_no,
            now=finished_at,
        )
        return delivering_task.mark_retrying(
            error_message=resolved_error_message,
            next_attempt_at=next_attempt_at,
        )

    def _error_message(self, dispatch_result: DispatchResult) -> str | None:
        if self._retry_policy.is_success(dispatch_result):
            return None

        if dispatch_result.error_message is not None:
            return dispatch_result.error_message

        if dispatch_result.status_code is not None:
            return f"HTTP {dispatch_result.status_code}"

        return "Unknown delivery failure"

    def _attempt_id(self, *, task_id: str, attempt_no: int) -> str:
        return f"{task_id}_attempt_{attempt_no}"

    def _log_delivery_result(
        self,
        *,
        task: NotificationTask,
        dispatch_result: DispatchResult,
        error_message: str | None,
    ) -> None:
        logger.info(
            f"notification.delivery.{task.status.value}",
            extra={
                "event": f"notification.delivery.{task.status.value}",
                "task_id": task.id,
                "status": task.status.value,
                "attempt_count": task.attempt_count,
                "max_attempts": task.max_attempts,
                "status_code": dispatch_result.status_code,
                "error_message": error_message,
            },
        )


class GetDeliveryAttemptsUseCase:
    def __init__(
        self,
        *,
        task_repository: NotificationTaskRepository,
        attempt_repository: DeliveryAttemptRepository,
    ) -> None:
        self._task_repository = task_repository
        self._attempt_repository = attempt_repository

    def execute(self, task_id: str) -> GetDeliveryAttemptsResult | None:
        task = self._task_repository.get(task_id)
        if task is None:
            return None

        attempts = sorted(
            self._attempt_repository.list_by_task_id(task_id),
            key=lambda attempt: attempt.attempt_no,
        )
        return GetDeliveryAttemptsResult(
            task_id=task.id,
            attempts=[
                DeliveryAttemptResult(
                    attempt_id=attempt.id,
                    attempt_no=attempt.attempt_no,
                    started_at=attempt.started_at,
                    finished_at=attempt.finished_at,
                    status_code=attempt.status_code,
                    success=attempt.success,
                    error_message=attempt.error_message,
                )
                for attempt in attempts
            ],
        )


class ListDeadLetterTasksUseCase:
    def __init__(self, *, repository: NotificationTaskRepository) -> None:
        self._repository = repository

    def execute(self, *, limit: int) -> ListDeadLetterTasksResult:
        return ListDeadLetterTasksResult(
            items=[
                DeadLetterTaskResult(
                    task_id=task.id,
                    url=task.target_request.url,
                    method=task.target_request.method,
                    attempt_count=task.attempt_count,
                    max_attempts=task.max_attempts,
                    last_error=task.last_error,
                    updated_at=task.updated_at,
                    status=task.status,
                )
                for task in self._repository.list_dead_letter(limit=limit)
            ]
        )


class NotificationCannotBeRetriedError(Exception):
    def __init__(self, task_id: str) -> None:
        super().__init__(f"Notification task cannot be retried: {task_id}")
        self.task_id = task_id


class ManualRetryNotificationUseCase:
    def __init__(self, *, repository: NotificationTaskRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def execute(self, task_id: str) -> ManualRetryNotificationResult | None:
        task = self._repository.get(task_id)
        if task is None:
            return None

        if not task.can_request_manual_retry():
            raise NotificationCannotBeRetriedError(task_id)

        retry_requested_at = self._clock.now()
        retrying_task = task.request_manual_retry(now=retry_requested_at)
        self._repository.save(retrying_task)
        logger.info(
            "notification.manual_retry.requested",
            extra={
                "event": "notification.manual_retry.requested",
                "task_id": retrying_task.id,
                "status": retrying_task.status.value,
                "attempt_count": retrying_task.attempt_count,
                "max_attempts": retrying_task.max_attempts,
                "status_code": None,
                "error_message": retrying_task.last_error,
            },
        )
        return ManualRetryNotificationResult(
            task_id=retrying_task.id,
            status=retrying_task.status,
            next_attempt_at=retry_requested_at,
        )
