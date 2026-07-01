import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status

from notification_service.application.dto import SubmitNotificationCommand
from notification_service.application.ports import IdGenerator, NotificationTaskRepository
from notification_service.application.use_cases import SubmitNotificationUseCase
from notification_service.infrastructure.id_generator import SequentialIdGenerator
from notification_service.infrastructure.repositories import InMemoryNotificationTaskRepository
from notification_service.interfaces.schemas import (
    SubmitNotificationRequest,
    SubmitNotificationResponse,
)


def create_app(
    *,
    internal_api_token: str | None = None,
    repository: NotificationTaskRepository | None = None,
    id_generator: IdGenerator | None = None,
) -> FastAPI:
    app = FastAPI(title="rc_nature Notification Service")
    expected_token = internal_api_token or os.getenv("INTERNAL_API_TOKEN")
    task_repository = repository or InMemoryNotificationTaskRepository()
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

    return app
