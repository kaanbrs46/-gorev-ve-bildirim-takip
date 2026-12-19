"""ADAPTER kalıbı - Adaptee'ler: dış servis taklitleri (her birinin arayüzü farklı)."""
from typing import Dict, List


class SmtpClient:
    def __init__(self, host: str = "smtp.example.com") -> None:
        self.host = host
        self.outbox: List[dict] = []

    def send_mail(self, to: str, subject: str, body: str) -> str:
        self.outbox.append({"to": to, "subject": subject, "body": body})
        return f"mail-{len(self.outbox)}"


class SmsGatewayApi:
    MAX_LEN = 160

    def __init__(self) -> None:
        self.sent: List[tuple] = []

    def send_text(self, number: str, text: str) -> int:
        if len(text) > self.MAX_LEN:
            raise ValueError(f"SMS {self.MAX_LEN} karakteri aşamaz.")
        self.sent.append((number, text))
        return len(self.sent)


class PushService:
    def __init__(self) -> None:
        self.pushed: List[dict] = []

    def push_message(self, token: str, title: str, payload: Dict[str, str]) -> bool:
        self.pushed.append({"token": token, "title": title, "payload": payload})
        return True
