"""Alan modeli: Task, Status, Priority, User. Task, Observer kalıbının Subject'idir."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from datetime import date
from enum import Enum, IntEnum
from typing import Optional

from domain.events import TaskEvent, TaskSubject
from domain.utils import normalize


class Status(Enum):
    TODO = (0, "Yapılacak")
    IN_PROGRESS = (1, "Devam ediyor")
    DONE = (2, "Tamamlandı")

    def __init__(self, order: int, label: str) -> None:
        self.order = order
        self.label = label

    @classmethod
    def parse(cls, text: str) -> "Status":
        aliases = {
            "todo": cls.TODO, "yapilacak": cls.TODO, "beklemede": cls.TODO,
            "in-progress": cls.IN_PROGRESS, "progress": cls.IN_PROGRESS,
            "devam": cls.IN_PROGRESS, "devam-ediyor": cls.IN_PROGRESS,
            "done": cls.DONE, "bitti": cls.DONE, "tamam": cls.DONE, "tamamlandi": cls.DONE,
        }
        try:
            return aliases[normalize(text)]
        except KeyError:
            raise ValueError(f"Geçersiz durum: '{text}' (yapilacak / devam / bitti)")


class Priority(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3

    @property
    def label(self) -> str:
        return {1: "Düşük", 2: "Orta", 3: "Yüksek"}[int(self)]

    @classmethod
    def parse(cls, text: str) -> "Priority":
        aliases = {
            "low": cls.LOW, "dusuk": cls.LOW, "1": cls.LOW,
            "medium": cls.MEDIUM, "orta": cls.MEDIUM, "2": cls.MEDIUM,
            "high": cls.HIGH, "yuksek": cls.HIGH, "3": cls.HIGH,
        }
        try:
            return aliases[normalize(text)]
        except KeyError:
            raise ValueError(f"Geçersiz öncelik: '{text}' (dusuk / orta / yuksek)")


@dataclass
class User:
    name: str
    email: str = ""
    phone: str = ""
    device_token: str = ""


class Task(TaskSubject):
    _ids = itertools.count(1)

    def __init__(self, title: str, owner: User, deadline: Optional[date] = None,
                 priority: Priority = Priority.MEDIUM) -> None:
        super().__init__()
        if not title or not title.strip():
            raise ValueError("Görev başlığı boş olamaz.")
        self.id = next(Task._ids)
        self.title = title.strip()
        self.owner = owner
        self.deadline = deadline
        self.priority = priority
        self.status = Status.TODO

    def set_status(self, new_status: Status, reason: str = "") -> bool:
        """Durumu değiştirir ve gözlemcileri bilgilendirir. Değişiklik yoksa False döner."""
        if new_status is self.status:
            return False
        old = self.status
        self.status = new_status
        self.notify(TaskEvent(self, old, new_status, reason))
        return True

    def __repr__(self) -> str:
        return f"Task(#{self.id} {self.title!r} {self.status.name})"
