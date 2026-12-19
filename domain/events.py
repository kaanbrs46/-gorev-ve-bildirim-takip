"""OBSERVER kalıbı - Subject ve Observer arayüzleri.

Roller:
  Subject          : TaskSubject (Task bu sınıftan türer)
  Observer         : TaskObserver (abc.ABC)
  ConcreteObserver : services/observers.py (NotificationObserver, ActivityLogObserver)
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from domain.task import Status, Task


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TaskEvent:
    task: "Task"
    old_status: "Status"
    new_status: "Status"
    reason: str = ""


class TaskObserver(ABC):
    @abstractmethod
    def update(self, event: TaskEvent) -> None:
        """Görev durumu değiştiğinde çağrılır."""


class TaskSubject:
    def __init__(self) -> None:
        self._observers: List[TaskObserver] = []

    def attach(self, observer: TaskObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: TaskObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: TaskEvent) -> None:
        for observer in list(self._observers):  # kopya: döngüde detach güvenli
            try:
                observer.update(event)
            except Exception:
                # Gözlemciler kaydedilen durum değişikliğinin yan etkileridir.
                logger.exception("Görev #%s için %s gözlemcisi başarısız oldu.",
                                 event.task.id, type(observer).__name__)
