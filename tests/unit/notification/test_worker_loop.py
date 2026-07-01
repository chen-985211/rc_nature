import asyncio
from collections.abc import Callable

import pytest

from notification_service.interfaces.api import run_delivery_worker


def test_should_continue_worker_loop_after_tick_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    worker = FlakyWorker()
    sleep_calls: list[float] = []

    async def fake_to_thread(func: Callable[[], int]) -> int:
        return func()

    async def fake_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)
        if len(sleep_calls) == 2:
            raise asyncio.CancelledError

    monkeypatch.setattr(asyncio, "to_thread", fake_to_thread)
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run_delivery_worker(worker, interval_seconds=0.01))  # type: ignore[arg-type]

    assert worker.calls == 2
    assert sleep_calls == [0.01, 0.01]


class FlakyWorker:
    def __init__(self) -> None:
        self.calls = 0

    def tick(self) -> int:
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("temporary database failure")
        return 0
