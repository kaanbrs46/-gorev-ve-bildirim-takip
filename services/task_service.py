"""Uygulama servisi: kalıpları birbirine bağlar (Facade). CLI yalnızca bunu kullanır."""
from datetime import date
from typing import Dict, List, Optional

from domain.commands import AddTaskCommand, ChangeStatusCommand, CommandManager, DeleteTaskCommand
from domain.strategies import canonical_strategy_name
from domain.task import Priority, Status, Task, User
from domain.task_list import TaskList
from domain.task_groups import TaskGroup, TaskLeaf
from domain.utils import normalize
from services.app_config import AppConfig
from services.notifier_factory import canonical_channel
from services.observers import ActivityLogObserver, NotificationObserver
from services.reports import DetailedReport, SummaryReport


class TaskService:
    def __init__(self, user: Optional[User] = None) -> None:
        self.user = user or User("Kaan", "kaan@example.com", "+90 555 000 00 00", "device-token-123")
        self.tasks = TaskList()
        self.commands = CommandManager()
        self._groups: Dict[str, TaskGroup] = {}
        self._group_parents: Dict[str, str] = {}
        self._grouped_tasks = set()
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

    def _get_group(self, name: str) -> TaskGroup:
        group = self._groups.get(name.strip().casefold())
        if group is None:
            raise ValueError(f"Grup bulunamadı: {name}")
        return group

    def create_group(self, name: str, parent_name: Optional[str] = None) -> TaskGroup:
        name = name.strip()
        key = name.casefold()
        if not name:
            raise ValueError("Grup adı boş olamaz.")
        if key in self._groups:
            raise ValueError(f"Grup adı zaten kullanılıyor: {name}")
        parent = self._get_group(parent_name) if parent_name is not None else None
        group = TaskGroup(name)
        if parent is not None:
            parent.add(group)
            self._group_parents[key] = parent.name
        self._groups[key] = group
        return group

    def add_to_group(self, task_id: int, group_name: str) -> TaskGroup:
        task = self.tasks.get(task_id)
        group = self._get_group(group_name)
        if task_id in self._grouped_tasks:
            raise ValueError(f"#{task_id} zaten bir gruba bağlı.")
        group.add(TaskLeaf(task))
        self._grouped_tasks.add(task_id)
        return group

    def list_groups(self) -> List[str]:
        return [f"{group.name} (üst grup: {self._group_parents[key]})"
                if key in self._group_parents else group.name
                for key, group in self._groups.items()]

    def report(self, kind: str, group_name: Optional[str] = None) -> str:
        reports = {"ozet": SummaryReport, "detay": DetailedReport}
        report_class = reports.get(normalize(kind))
        if report_class is None:
            raise ValueError("Rapor türü özet veya detay olmalı.")
        tasks = self.list_tasks()
        scope = "Tüm görevler"
        if group_name is not None:
            group = self._get_group(group_name)
            members = {task.id for task in group.iter_tasks()}
            # Silinen görevler listeden düşer, geri alındığında aynı üyelik görünür.
            tasks = [task for task in tasks if task.id in members]
            scope = group.name
        return report_class().generate(scope, tasks)

    def set_channel(self, name: str) -> str:
        AppConfig().notification_channel = canonical_channel(name)
        return AppConfig().notification_channel

    def set_sort(self, name: str) -> str:
        AppConfig().default_sort = canonical_strategy_name(name)
        return AppConfig().default_sort

    def drain_notifications(self) -> List[str]:
        return self._notification_observer.drain()
