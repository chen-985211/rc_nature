import httpx

from notification_service.application.dto import DispatchResult
from notification_service.domain.models import TargetRequest


class HttpNotificationDispatcher:
    def __init__(self, *, timeout_seconds: float = 5.0) -> None:
        self._timeout_seconds = timeout_seconds

    def dispatch(self, request: TargetRequest) -> DispatchResult:
        try:
            if request.body is None:
                response = httpx.request(
                    method=request.method,
                    url=request.url,
                    headers=request.headers,
                    timeout=self._timeout_seconds,
                )
            else:
                response = httpx.request(
                    method=request.method,
                    url=request.url,
                    headers=request.headers,
                    json=request.body,
                    timeout=self._timeout_seconds,
                )
        except httpx.TimeoutException as exc:
            return DispatchResult(error_message=f"timeout: {exc}")
        except httpx.RequestError as exc:
            return DispatchResult(error_message=str(exc))

        return DispatchResult(status_code=response.status_code)
