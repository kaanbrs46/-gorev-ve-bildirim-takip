"""STRATEGY - Context. COMMAND - Receiver."""
from typing import Iterator, List, Optional

from domain.strategies import SortStrategy, get_strategy
from domain.task import Task
from services.app_config import AppConfig


class TaskList:
    def __init__(self, strategy: Optional[SortStrategy] = None) -> None:
        self._tasks: List[Task] = []
        self._strategy = strategy  # None ise AppConfig'teki varsayılan kullanılır

    # --- Strategy ---
    def set_strategy(self, strategy: Optional[SortStrategy]) -> None:
        self._strategy = strategy

    @property
    def strategy(self) -> SortStrategy:
        return self._strategy or get_strategy(AppConfig().default_sort)

    def sorted_tasks(self) -> List[Task]:
        return self.strategy.sort(self._tasks)

    # --- Command'ların kullandığı receiver işlemleri ---
    def add(self, task: Task) -> None:
        self._tasks.append(task)

    def insert(self, index: int, task: Task) -> None:
        self._tasks.insert(index, task)

    def remove(self, task: Task) -> None:
        self._tasks.remove(task)

    def index_of(self, task: Task) -> int:
        return self._tasks.index(task)

    def get(self, task_id: int) -> Task:
        for t in self._tasks:
            if t.id == task_id:
                return t
        raise ValueError(f"#{task_id} numaralı görev bulunamadı.")

    def __len__(self) -> int:
        return len(self._tasks)

    def __iter__(self) -> Iterator[Task]:
        return iter(list(self._tasks))
