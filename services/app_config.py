"""SINGLETON kalıbı - uygulama genelinde tek ayar yöneticisi.

Tutulanlar: bildirim kanalı tercihi, varsayılan sıralama stratejisi, ortak ActivityLog.
__new__ + threading.Lock + çift kontrol (double-checked locking) ile thread-safe'tir.
"""
import threading
from datetime import datetime
from typing import List, Optional


class ActivityLog:
    def __init__(self) -> None:
        self._entries: List[str] = []
        self._lock = threading.Lock()

    def add(self, message: str) -> None:
        with self._lock:
            self._entries.append(f"[{datetime.now():%d.%m.%Y %H:%M:%S}] {message}")

    def entries(self, last: Optional[int] = None) -> List[str]:
        if last is not None and last <= 0:
            return []
        with self._lock:
            return list(self._entries if last is None else self._entries[-last:])


class AppConfig:
    _instance: Optional["AppConfig"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "AppConfig":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst.notification_channel = "email"
                    inst.default_sort = "deadline"
                    inst.activity_log = ActivityLog()
                    cls._instance = inst
        return cls._instance

    @classmethod
    def reset_for_tests(cls) -> None:
        with cls._lock:
            cls._instance = None
