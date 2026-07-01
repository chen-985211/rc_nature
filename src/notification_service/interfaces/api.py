import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status

from notification_service.application.dto import SubmitNotificationCommand
from notification_service.application.ports import IdGenerator, NotificationTaskRepository
from notification_service.application.use_cases import (
    GetNotificationStatusUseCase,
    SubmitNotificationUseCase,
)
from notification_service.infrastructure.database import (
    create_engine_from_url,
    create_session_factory,
    init_database,
)
from notification_service.infrastructure.id_generator import SequentialIdGenerator
from notification_service.infrastructure.repositories import SqlAlchemyNotificationTaskRepository
from notification_service.interfaces.schemas import (
    NotificationStatusResponse,
    SubmitNotificationRequest,
    SubmitNotificationResponse,
)


def create_app(
    *,
    internal_api_token: str | None = None,
    database_url: str | None = None,
    repository: NotificationTaskRepository | None = None,
    id_generator: IdGenerator | None = None,
) -> FastAPI:
    app = FastAPI(title="rc_nature Notification Service")
    expected_token = internal_api_token or os.getenv("INTERNAL_API_TOKEN")
    task_repository = repository or create_sqlalchemy_repository(database_url)
    task_id_generator = id_generator or SequentialIdGenerator()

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
    resolved_database_url = resolve_database_url(database_url)
    engine = create_engine_from_url(resolved_database_url)
    init_database(engine)
    return SqlAlchemyNotificationTaskRepository(create_session_factory(engine))


def resolve_database_url(database_url: str | None) -> str:
    if database_url is not None:
        return database_url

    env_database_url = os.getenv("DATABASE_URL")
    if env_database_url is not None:
        return env_database_url

    return "sqlite:///./notification_service.db"
