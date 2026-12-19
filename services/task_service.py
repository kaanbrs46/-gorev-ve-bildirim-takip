"""Uygulama servisi: kalıpları birbirine bağlar (Facade). CLI yalnızca bunu kullanır."""
from datetime import date
from typing import List, Optional

from domain.commands import AddTaskCommand, ChangeStatusCommand, CommandManager, DeleteTaskCommand
from domain.strategies import canonical_strategy_name
from domain.task import Priority, Status, Task, User
from domain.task_list import TaskList
from services.app_config import AppConfig
from services.notifier_factory import canonical_channel
from services.observers import ActivityLogObserver, NotificationObserver


class TaskService:
    def __init__(self, user: Optional[User] = None) -> None:
        self.user = user or User("Kaan", "kaan@example.com", "+90 555 000 00 00", "device-token-123")
        self.tasks = TaskList()
        self.commands = CommandManager()
        self._notification_observer = NotificationObserver()
        self._log_observer = ActivityLogObserver()

    def create_task(self, title: str, deadline: Optional[date] = None,
                    priority: Priority = Priority.MEDIUM) -> Task:
        task = Task(title, self.user, deadline, priority)
        task.attach(self._notification_observer)
        task.attach(self._log_observer)
        self.commands.run(AddTaskCommand(self.tasks, task))
        return task

    def change_status(self, task_id: int, status: Status) -> Task:
        task = self.tasks.get(task_id)
        if task.status is status:
            raise ValueError(f"#{task_id} zaten '{status.label}' durumunda.")
        self.commands.run(ChangeStatusCommand(task, status))
        return task

    def delete_task(self, task_id: int) -> Task:
        task = self.tasks.get(task_id)
        self.commands.run(DeleteTaskCommand(self.tasks, task))
        return task

    def undo(self) -> Optional[str]:
        return self.commands.undo()

    def redo(self) -> Optional[str]:
        return self.commands.redo()

    def list_tasks(self) -> List[Task]:
        return self.tasks.sorted_tasks()

    def set_channel(self, name: str) -> str:
        AppConfig().notification_channel = canonical_channel(name)
        return AppConfig().notification_channel

    def set_sort(self, name: str) -> str:
        AppConfig().default_sort = canonical_strategy_name(name)
        return AppConfig().default_sort

    def drain_notifications(self) -> List[str]:
        return self._notification_observer.drain()
