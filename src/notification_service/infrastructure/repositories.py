import json
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from notification_service.domain.models import NotificationTask, TargetRequest, TaskStatus
from notification_service.infrastructure.orm_models import NotificationTaskRecord


class InMemoryNotificationTaskRepository:
    def __init__(self) -> None:
        self._tasks_by_id: dict[str, NotificationTask] = {}
        self._task_ids_by_idempotency_key: dict[str, str] = {}

    def save(self, task: NotificationTask) -> None:
        self._tasks_by_id[task.id] = task
        if task.idempotency_key is not None:
            self._task_ids_by_idempotency_key[task.idempotency_key] = task.id

    def get(self, task_id: str) -> NotificationTask | None:
        return self._tasks_by_id.get(task_id)

    def find_by_idempotency_key(self, idempotency_key: str) -> NotificationTask | None:
        task_id = self._task_ids_by_idempotency_key.get(idempotency_key)
        if task_id is None:
            return None
        return self.get(task_id)

    def list_all(self) -> list[NotificationTask]:
        return list(self._tasks_by_id.values())


class SqlAlchemyNotificationTaskRepository:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    def save(self, task: NotificationTask) -> None:
        with self._session_factory() as session:
            existing_record = session.get(NotificationTaskRecord, task.id)
            now = datetime.now(UTC).replace(tzinfo=None)
            if existing_record is None:
                session.add(self._to_record(task, created_at=now, updated_at=now))
            else:
                self._update_record(existing_record, task, updated_at=now)
            session.commit()

    def get(self, task_id: str) -> NotificationTask | None:
        with self._session_factory() as session:
            record = session.get(NotificationTaskRecord, task_id)
            if record is None:
                return None
            return self._to_domain(record)

    def find_by_idempotency_key(self, idempotency_key: str) -> NotificationTask | None:
        with self._session_factory() as session:
            record = (
                session.query(NotificationTaskRecord)
                .filter(NotificationTaskRecord.idempotency_key == idempotency_key)
                .one_or_none()
            )
            if record is None:
                return None
            return self._to_domain(record)

    def _to_record(
        self,
        task: NotificationTask,
        *,
        created_at: datetime,
        updated_at: datetime,
    ) -> NotificationTaskRecord:
        return NotificationTaskRecord(
            id=task.id,
            url=task.target_request.url,
            method=task.target_request.method,
            headers_json=json.dumps(task.target_request.headers),
            body_json=json.dumps(task.target_request.body),
            status=task.status.value,
            attempt_count=task.attempt_count,
            max_attempts=task.max_attempts,
            idempotency_key=task.idempotency_key,
            last_error=task.last_error,
            next_attempt_at=task.next_attempt_at,
            created_at=created_at,
            updated_at=updated_at,
        )

    def _update_record(
        self,
        record: NotificationTaskRecord,
        task: NotificationTask,
        *,
        updated_at: datetime,
    ) -> None:
        record.url = task.target_request.url
        record.method = task.target_request.method
        record.headers_json = json.dumps(task.target_request.headers)
        record.body_json = json.dumps(task.target_request.body)
        record.status = task.status.value
        record.attempt_count = task.attempt_count
        record.max_attempts = task.max_attempts
        record.idempotency_key = task.idempotency_key
        record.last_error = task.last_error
        record.next_attempt_at = task.next_attempt_at
        record.updated_at = updated_at

    def _to_domain(self, record: NotificationTaskRecord) -> NotificationTask:
        return NotificationTask(
            id=record.id,
            target_request=TargetRequest(
                url=record.url,
                method=record.method,
                headers=json.loads(record.headers_json),
                body=json.loads(record.body_json),
            ),
            status=TaskStatus(record.status),
            attempt_count=record.attempt_count,
            max_attempts=record.max_attempts,
            idempotency_key=record.idempotency_key,
            last_error=record.last_error,
            next_attempt_at=record.next_attempt_at,
        )
