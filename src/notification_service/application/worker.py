from notification_service.application.ports import Clock, NotificationTaskRepository
from notification_service.application.use_cases import DeliverNotificationTaskUseCase


class NotificationDeliveryWorker:
    def __init__(
        self,
        *,
        task_repository: NotificationTaskRepository,
        deliver_use_case: DeliverNotificationTaskUseCase,
        clock: Clock,
        batch_size: int,
    ) -> None:
        self._task_repository = task_repository
        self._deliver_use_case = deliver_use_case
        self._clock = clock
        self._batch_size = batch_size

    def tick(self) -> int:
        due_tasks = self._task_repository.list_due_for_delivery(
            limit=self._batch_size,
            now=self._clock.now(),
        )
        delivered_count = 0
        for task in due_tasks:
            result = self._deliver_use_case.execute(task.id)
            if result is not None:
                delivered_count += 1
        return delivered_count
