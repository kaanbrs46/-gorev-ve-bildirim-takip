"""COMMAND kalıbı - geri al / yinele.

Roller:
  Command         : Command (abc.ABC)
  ConcreteCommand : AddTaskCommand, DeleteTaskCommand, ChangeStatusCommand
  Invoker         : CommandManager
  Receiver        : TaskList, Task
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from domain.task import Status, Task
from domain.task_list import TaskList
from services.app_config import AppConfig


class Command(ABC):
    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...

    @abstractmethod
    def describe(self) -> str: ...


class AddTaskCommand(Command):
    def __init__(self, task_list: TaskList, task: Task) -> None:
        self._list, self._task = task_list, task

    def execute(self) -> None:
        self._list.add(self._task)

    def undo(self) -> None:
        self._list.remove(self._task)

    def describe(self) -> str:
        return f"Görev eklendi: #{self._task.id} {self._task.title}"


class DeleteTaskCommand(Command):
    def __init__(self, task_list: TaskList, task: Task) -> None:
        self._list, self._task = task_list, task
        self._index = 0

    def execute(self) -> None:
        self._index = self._list.index_of(self._task)
        self._list.remove(self._task)

    def undo(self) -> None:
        self._list.insert(self._index, self._task)  # eski konumuna döner

    def describe(self) -> str:
        return f"Görev silindi: #{self._task.id} {self._task.title}"


class ChangeStatusCommand(Command):
    def __init__(self, task: Task, new_status: Status) -> None:
        self._task, self._new = task, new_status
        self._old: Optional[Status] = None
        self._executed_before = False

    def execute(self) -> None:
        self._old = self._task.status
        # Observer zinciri tetiklenir: bildirim + etkinlik kaydı
        self._task.set_status(self._new, "yinelendi" if self._executed_before else "")
        self._executed_before = True

    def undo(self) -> None:
        self._task.set_status(self._old, "geri alındı")  # Observer yine tetiklenir

    def describe(self) -> str:
        return f"Durum değişti: #{self._task.id} {self._task.title} -> {self._new.label}"


class CommandManager:
    """Invoker: geri alma ve yineleme yığınlarını yönetir."""

    def __init__(self) -> None:
        self._undo_stack: List[Command] = []
        self._redo_stack: List[Command] = []

    def run(self, command: Command) -> None:
        command.execute()
        self._undo_stack.append(command)
        self._redo_stack.clear()  # yeni işlemden sonra eski "ileri" geçmişi geçersizdir
        AppConfig().activity_log.add(f"ÇALIŞTIR  {command.describe()}")

    def undo(self) -> Optional[str]:
        if not self._undo_stack:
            return None
        command = self._undo_stack[-1]
        command.undo()
        self._undo_stack.pop()
        self._redo_stack.append(command)
        AppConfig().activity_log.add(f"GERİ AL   {command.describe()}")
        return command.describe()

    def redo(self) -> Optional[str]:
        if not self._redo_stack:
            return None
        command = self._redo_stack[-1]
        command.execute()
        self._redo_stack.pop()
        self._undo_stack.append(command)
        AppConfig().activity_log.add(f"YİNELE    {command.describe()}")
        return command.describe()

    def history(self) -> List[str]:
        return [c.describe() for c in self._undo_stack]
