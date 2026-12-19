"""ADAPTER kalıbı.

Roller:
  Target  : Notifier (abc.ABC)  -> tek arayüz: send()
  Adapter : EmailNotifierAdapter, SmsNotifierAdapter, PushNotifierAdapter
  Adaptee : SmtpClient, SmsGatewayApi, PushService (infrastructure/)
"""
from abc import ABC, abstractmethod

from domain.task import User
from infrastructure.external_clients import PushService, SmsGatewayApi, SmtpClient


class NotificationError(Exception):
    """Bildirim gönderilemedi (eksik iletişim bilgisi, servis hatası vb.)."""


class Notifier(ABC):
    channel = ""

    @abstractmethod
    def send(self, recipient: User, message: str) -> str:
        """Mesajı gönderir; kullanıcıya gösterilecek teslimat özetini döndürür."""


class EmailNotifierAdapter(Notifier):
    channel = "email"

    def __init__(self, client: SmtpClient) -> None:
        self._client = client

    def send(self, recipient: User, message: str) -> str:
        if not recipient.email:
            raise NotificationError("e-posta adresi tanımlı değil")
        self._client.send_mail(to=recipient.email, subject="Görev bildirimi", body=message)
        return f"E-posta -> {recipient.email}: {message}"


class SmsNotifierAdapter(Notifier):
    channel = "sms"

    def __init__(self, gateway: SmsGatewayApi) -> None:
        self._gateway = gateway

    def send(self, recipient: User, message: str) -> str:
        if not recipient.phone:
            raise NotificationError("telefon numarası tanımlı değil")
        text = message if len(message) <= SmsGatewayApi.MAX_LEN else message[:157] + "..."
        try:
            self._gateway.send_text(recipient.phone, text)
        except ValueError as exc:
            raise NotificationError(str(exc)) from exc
        return f"SMS -> {recipient.phone}: {text}"


class PushNotifierAdapter(Notifier):
    channel = "push"

    def __init__(self, service: PushService) -> None:
        self._service = service

    def send(self, recipient: User, message: str) -> str:
        if not recipient.device_token:
            raise NotificationError("cihaz anahtarı (token) tanımlı değil")
        self._service.push_message(recipient.device_token, "Görev bildirimi", {"body": message})
        return f"Push -> {recipient.device_token}: {message}"
