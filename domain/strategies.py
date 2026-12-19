"""STRATEGY kalıbı - görev sıralama algoritmaları.

Roller:
  Context          : TaskList (domain/task_list.py)
  Strategy         : SortStrategy (abc.ABC)
  ConcreteStrategy : DeadlineSortStrategy, PrioritySortStrategy, StatusSortStrategy
"""
from abc import ABC, abstractmethod
from datetime import date
from typing import Dict, List, Type

from domain.task import Task
from domain.utils import normalize


class SortStrategy(ABC):
    name = ""
    label = ""

    @abstractmethod
    def sort(self, tasks: List[Task]) -> List[Task]:
        """Yeni bir sıralı liste döndürür; girdiyi değiştirmez."""


class DeadlineSortStrategy(SortStrategy):
    name, label = "deadline", "Son tarih (yakın olan önce)"

    def sort(self, tasks):
        return sorted(tasks, key=lambda t: (t.deadline is None, t.deadline or date.max))


class PrioritySortStrategy(SortStrategy):
    name, label = "priority", "Öncelik (yüksek olan önce)"

    def sort(self, tasks):
        return sorted(tasks, key=lambda t: (-int(t.priority), t.deadline is None,
                                            t.deadline or date.max))


class StatusSortStrategy(SortStrategy):
    name, label = "status", "Durum (yapılacak, devam eden, tamamlanan)"

    def sort(self, tasks):
        return sorted(tasks, key=lambda t: (t.status.order, t.deadline is None,
                                            t.deadline or date.max))


_STRATEGIES: Dict[str, Type[SortStrategy]] = {
    c.name: c for c in (DeadlineSortStrategy, PrioritySortStrategy, StatusSortStrategy)
}
_ALIASES = {"tarih": "deadline", "son-tarih": "deadline", "oncelik": "priority", "durum": "status"}


def register_strategy(cls: Type[SortStrategy]) -> None:
    """Yeni ölçüt eklemek için mevcut kodu değiştirmek gerekmez."""
    _STRATEGIES[cls.name] = cls


def canonical_strategy_name(name: str) -> str:
    key = normalize(name)
    key = _ALIASES.get(key, key)
    if key not in _STRATEGIES:
        raise ValueError(f"Bilinmeyen sıralama: '{name}' (seçenekler: {', '.join(available_strategies())})")
    return key


def available_strategies() -> List[str]:
    return sorted(_STRATEGIES)


def get_strategy(name: str) -> SortStrategy:
    return _STRATEGIES[canonical_strategy_name(name)]()
