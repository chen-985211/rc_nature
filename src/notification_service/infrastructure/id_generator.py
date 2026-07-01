from uuid import uuid4


class UuidIdGenerator:
    def new_id(self) -> str:
        return str(uuid4())


class StaticIdGenerator:
    def __init__(self, task_id: str) -> None:
        self._task_id = task_id

    def new_id(self) -> str:
        return self._task_id


class SequentialIdGenerator:
    def __init__(self, *, prefix: str = "task") -> None:
        self._prefix = prefix
        self._next_id = 1

    def new_id(self) -> str:
        task_id = f"{self._prefix}_{self._next_id}"
        self._next_id += 1
        return task_id
