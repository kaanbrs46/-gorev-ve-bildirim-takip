"""FACTORY METHOD kalıbı.

Roller:
  Creator         : NotifierFactory (abc.ABC)  -> create_notifier() fabrika metodu
  ConcreteCreator : EmailNotifierFactory, SmsNotifierFactory, PushNotifierFactory
  Product         : Notifier (services/notifiers.py)
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Type

from domain.task import User
from domain.utils import normalize
from infrastructure.external_clients import PushService, SmsGatewayApi, SmtpClient
from services.app_config import AppConfig
from services.notifiers import (EmailNotifierAdapter, Notifier, PushNotifierAdapter,
                                SmsNotifierAdapter)


class NotifierFactory(ABC):
    @abstractmethod
    def create_notifier(self) -> Notifier:
        """Somut sınıfı bilmeden kullanılacak Notifier'ı üretir (fabrika metodu)."""

    def notify(self, recipient: User, message: str) -> str:
        return self.create_notifier().send(recipient, message)


class EmailNotifierFactory(NotifierFactory):
    def __init__(self, client: Optional[SmtpClient] = None) -> None:
        self._client = client or SmtpClient()

    def create_notifier(self) -> Notifier:
        return EmailNotifierAdapter(self._client)


class SmsNotifierFactory(NotifierFactory):
    def __init__(self, gateway: Optional[SmsGatewayApi] = None) -> None:
        self._gateway = gateway or SmsGatewayApi()

    def create_notifier(self) -> Notifier:
        return SmsNotifierAdapter(self._gateway)


class PushNotifierFactory(NotifierFactory):
    def __init__(self, service: Optional[PushService] = None) -> None:
        self._service = service or PushService()

    def create_notifier(self) -> Notifier:
        return PushNotifierAdapter(self._service)


_FACTORIES: Dict[str, Type[NotifierFactory]] = {
    "email": EmailNotifierFactory,
    "sms": SmsNotifierFactory,
    "push": PushNotifierFactory,
}
_ALIASES = {"eposta": "email", "e-posta": "email", "mail": "email"}


def register_factory(channel: str, factory_cls: Type[NotifierFactory]) -> None:
    """Yeni kanal eklemek için mevcut kodu değiştirmek gerekmez."""
    _FACTORIES[normalize(channel)] = factory_cls


def available_channels() -> List[str]:
    return sorted(_FACTORIES)


def canonical_channel(channel: str) -> str:
    key = normalize(channel)
    key = _ALIASES.get(key, key)
    if key not in _FACTORIES:
        raise ValueError(f"Bilinmeyen kanal: '{channel}' (seçenekler: {', '.join(available_channels())})")
    return key


def factory_for(channel: Optional[str] = None) -> NotifierFactory:
    """Kanal verilmezse AppConfig'teki (Singleton) kullanıcı tercihi kullanılır."""
    return _FACTORIES[canonical_channel(channel or AppConfig().notification_channel)]()
