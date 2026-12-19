"""Composite kalıbı: görev yaprakları ve iç içe görev grupları."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator, List

from domain.task import Task


class TaskComponent(ABC):
    @abstractmethod
    def iter_tasks(self) -> Iterator[Task]:
        """Bu bileşendeki görevleri sırayla döndürür."""


@dataclass(frozen=True)
class TaskLeaf(TaskComponent):
    task: Task

    def iter_tasks(self) -> Iterator[Task]:
        yield self.task


class TaskGroup(TaskComponent):
    def __init__(self, name: str) -> None:
        self.name = name
        self._children: List[TaskComponent] = []

    def add(self, child: TaskComponent) -> None:
        self._children.append(child)

    def iter_tasks(self) -> Iterator[Task]:
        for child in self._children:
            yield from child.iter_tasks()
