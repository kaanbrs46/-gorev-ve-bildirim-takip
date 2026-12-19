"""OBSERVER kalıbı - ConcreteObserver'lar."""
from typing import Dict, List

from domain.events import TaskEvent, TaskObserver
from services.app_config import AppConfig
from services.notifier_factory import NotifierFactory, factory_for
from services.notifiers import NotificationError


class NotificationObserver(TaskObserver):
    """Durum değişince kullanıcının tercih ettiği kanaldan bildirim gönderir."""

    def __init__(self) -> None:
        self._factories: Dict[str, NotifierFactory] = {}
        self._deliveries: List[str] = []

    def _factory(self, channel: str) -> NotifierFactory:
        if channel not in self._factories:
            self._factories[channel] = factory_for(channel)  # Factory Method
        return self._factories[channel]

    def update(self, event: TaskEvent) -> None:
        channel = AppConfig().notification_channel  # Singleton
        suffix = f" ({event.reason})" if event.reason else ""
        message = (f"'{event.task.title}': {event.old_status.label} -> "
                   f"{event.new_status.label}{suffix}")
        try:
            result = self._factory(channel).notify(event.task.owner, message)  # Adapter
        except NotificationError as exc:
            result = f"Bildirim gönderilemedi [{channel}]: {exc}"
            AppConfig().activity_log.add(result)
        self._deliveries.append(result)

    def drain(self) -> List[str]:
        out, self._deliveries = self._deliveries, []
        return out


class ActivityLogObserver(TaskObserver):
    """Durum değişikliklerini ortak etkinlik kaydına yazar."""

    def update(self, event: TaskEvent) -> None:
        suffix = f" ({event.reason})" if event.reason else ""
        AppConfig().activity_log.add(
            f"DURUM     #{event.task.id} {event.task.title}: "
            f"{event.old_status.label} -> {event.new_status.label}{suffix}")
