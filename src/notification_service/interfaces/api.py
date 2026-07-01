import asyncio
import logging
import os
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager, suppress
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status

from notification_service.application.dto import SubmitNotificationCommand
from notification_service.application.ports import (
    Clock,
    DeliveryAttemptRepository,
    IdGenerator,
    NotificationDispatcher,
    NotificationTaskRepository,
)
from notification_service.application.retry_policy import RetryPolicy
from notification_service.application.use_cases import (
    DeliverNotificationTaskUseCase,
    GetNotificationStatusUseCase,
    SubmitNotificationUseCase,
)
from notification_service.application.worker import NotificationDeliveryWorker
from notification_service.infrastructure.clock import SystemClock
from notification_service.infrastructure.database import (
    create_engine_from_url,
    create_session_factory,
    init_database,
)
from notification_service.infrastructure.dispatchers import HttpNotificationDispatcher
from notification_service.infrastructure.id_generator import SequentialIdGenerator
from notification_service.infrastructure.repositories import (
    SqlAlchemyDeliveryAttemptRepository,
    SqlAlchemyNotificationTaskRepository,
)
from notification_service.interfaces.schemas import (
    NotificationStatusResponse,
    SubmitNotificationRequest,
    SubmitNotificationResponse,
)

logger = logging.getLogger(__name__)


def create_app(
    *,
    internal_api_token: str | None = None,
    database_url: str | None = None,
    repository: NotificationTaskRepository | None = None,
    delivery_attempt_repository: DeliveryAttemptRepository | None = None,
    dispatcher: NotificationDispatcher | None = None,
    id_generator: IdGenerator | None = None,
    worker_enabled: bool | None = None,
    worker_interval_seconds: float | None = None,
    worker_batch_size: int | None = None,
) -> FastAPI:
    expected_token = internal_api_token or os.getenv("INTERNAL_API_TOKEN")
    sql_task_repository, sql_attempt_repository = create_sqlalchemy_repositories(database_url)
    task_repository = repository or sql_task_repository
    attempt_repository = delivery_attempt_repository or sql_attempt_repository
    task_id_generator = id_generator or SequentialIdGenerator()
    clock = SystemClock()
    delivery_worker = create_delivery_worker(
        task_repository=task_repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher or HttpNotificationDispatcher(),
        clock=clock,
        enabled=resolve_worker_enabled(worker_enabled),
        batch_size=resolve_worker_batch_size(worker_batch_size),
    )
    app = FastAPI(
        title="rc_nature Notification Service",
        lifespan=(
            create_worker_lifespan(
                delivery_worker,
                interval_seconds=resolve_worker_interval_seconds(worker_interval_seconds),
            )
            if delivery_worker is not None
            else None
        ),
    )

    def require_internal_token(
        x_internal_token: Annotated[str | None, Header(alias="X-Internal-Token")] = None,
    ) -> None:
        if expected_token is None or x_internal_token != expected_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid internal token",
            )

    @app.post(
        "/notifications",
        response_model=SubmitNotificationResponse,
        status_code=status.HTTP_202_ACCEPTED,
        dependencies=[Depends(require_internal_token)],
    )
    def submit_notification(request: SubmitNotificationRequest) -> SubmitNotificationResponse:
        use_case = SubmitNotificationUseCase(
            repository=task_repository,
            id_generator=task_id_generator,
        )
        result = use_case.execute(
            SubmitNotificationCommand(
                url=request.url,
                method=request.method,
                headers=request.headers,
                body=request.body,
                idempotency_key=request.idempotency_key,
                max_attempts=request.max_attempts,
            )
        )
        return SubmitNotificationResponse(task_id=result.task_id, status=result.status.value)

    @app.get(
        "/notifications/{task_id}",
        response_model=NotificationStatusResponse,
        status_code=status.HTTP_200_OK,
        dependencies=[Depends(require_internal_token)],
    )
    def get_notification_status(task_id: str) -> NotificationStatusResponse:
        use_case = GetNotificationStatusUseCase(repository=task_repository)
        result = use_case.execute(task_id)
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification task not found",
            )

        return NotificationStatusResponse(
            task_id=result.task_id,
            status=result.status.value,
            attempt_count=result.attempt_count,
            max_attempts=result.max_attempts,
            last_error=result.last_error,
            next_attempt_at=result.next_attempt_at,
        )

    return app


def create_sqlalchemy_repository(database_url: str | None) -> SqlAlchemyNotificationTaskRepository:
    task_repository, _ = create_sqlalchemy_repositories(database_url)
    return task_repository


def create_sqlalchemy_repositories(
    database_url: str | None,
) -> tuple[SqlAlchemyNotificationTaskRepository, SqlAlchemyDeliveryAttemptRepository]:
    resolved_database_url = resolve_database_url(database_url)
    engine = create_engine_from_url(resolved_database_url)
    init_database(engine)
    session_factory = create_session_factory(engine)
    return (
        SqlAlchemyNotificationTaskRepository(session_factory),
        SqlAlchemyDeliveryAttemptRepository(session_factory),
    )


def resolve_database_url(database_url: str | None) -> str:
    if database_url is not None:
        return database_url

    env_database_url = os.getenv("DATABASE_URL")
    if env_database_url is not None:
        return env_database_url

    return "sqlite:///./notification_service.db"


def resolve_worker_enabled(worker_enabled: bool | None) -> bool:
    if worker_enabled is not None:
        return worker_enabled

    value = os.getenv("DELIVERY_WORKER_ENABLED", "false").strip().lower()
    return value in {"1", "true", "yes", "on"}


def resolve_worker_interval_seconds(worker_interval_seconds: float | None) -> float:
    if worker_interval_seconds is not None:
        return worker_interval_seconds

    return float(os.getenv("DELIVERY_WORKER_INTERVAL_SECONDS", "2"))


def resolve_worker_batch_size(worker_batch_size: int | None) -> int:
    if worker_batch_size is not None:
        return worker_batch_size

    return int(os.getenv("DELIVERY_WORKER_BATCH_SIZE", "10"))


def create_delivery_worker(
    *,
    task_repository: NotificationTaskRepository,
    attempt_repository: DeliveryAttemptRepository,
    dispatcher: NotificationDispatcher,
    clock: Clock,
    enabled: bool,
    batch_size: int,
) -> NotificationDeliveryWorker | None:
    if not enabled:
        return None

    deliver_use_case = DeliverNotificationTaskUseCase(
        task_repository=task_repository,
        attempt_repository=attempt_repository,
        dispatcher=dispatcher,
        retry_policy=RetryPolicy(),
        clock=clock,
    )
    return NotificationDeliveryWorker(
        task_repository=task_repository,
        deliver_use_case=deliver_use_case,
        clock=clock,
        batch_size=batch_size,
    )


def create_worker_lifespan(
    worker: NotificationDeliveryWorker,
    *,
    interval_seconds: float,
) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(run_delivery_worker(worker, interval_seconds=interval_seconds))
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    return lifespan


async def run_delivery_worker(
    worker: NotificationDeliveryWorker,
    *,
    interval_seconds: float,
) -> None:
    while True:
        try:
            await asyncio.to_thread(worker.tick)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Delivery worker tick failed")
        await asyncio.sleep(interval_seconds)
