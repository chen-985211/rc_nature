from notification_service.application.dto import (
    GetNotificationStatusResult,
    SubmitNotificationCommand,
    SubmitNotificationResult,
)
from notification_service.application.ports import IdGenerator, NotificationTaskRepository
from notification_service.domain.models import NotificationTask, TargetRequest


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
