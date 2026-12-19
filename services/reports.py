"""Template Method kalıbı: ortak akış, farklı rapor ayrıntıları."""
from abc import ABC, abstractmethod
from collections import Counter
from typing import List

from domain.task import Status, Task
from domain.utils import format_date


def render(tasks: List[Task]) -> str:
    if not tasks:
        return "Görev yok."
    rows = [("ID", "Başlık", "Son Tarih", "Öncelik", "Durum")]
    rows += [(str(t.id), t.title, format_date(t.deadline), t.priority.label, t.status.label)
             for t in tasks]
    widths = [max(len(r[i]) for r in rows) for i in range(5)]
    lines = [" | ".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    lines.insert(1, "-+-".join("-" * w for w in widths))
    return "\n".join(lines)


class TaskReport(ABC):
    title: str

    def generate(self, scope: str, tasks: List[Task]) -> str:
        counts = Counter(task.status for task in tasks)
        statuses = " | ".join(f"{status.label}: {counts[status]}" for status in Status)
        lines = [f"{self.title} — {scope}", f"Toplam: {len(tasks)}", statuses]
        lines.extend(self.details(tasks))
        return "\n".join(lines)

    @abstractmethod
    def details(self, tasks: List[Task]) -> List[str]:
        """Rapor türüne özgü satırları üretir."""


class SummaryReport(TaskReport):
    title = "Özet rapor"

    def details(self, tasks: List[Task]) -> List[str]:
        completed = sum(task.status is Status.DONE for task in tasks)
        percent = 100 * completed / len(tasks) if tasks else 0
        return [f"Tamamlanma: %{percent:.1f}"]


class DetailedReport(TaskReport):
    title = "Ayrıntılı rapor"

    def details(self, tasks: List[Task]) -> List[str]:
        return ["", render(tasks)]
