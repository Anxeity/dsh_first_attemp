"""Контракты RAG: протоколы и типы (контракт для тестов — как OrderRepository в api/)."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Source:
    """Чанк из базы знаний, найденный по запросу."""

    title: str  # заголовок документа
    excerpt: str  # фрагмент текста (укороченный)
    score: float  # косинусное сходство, 0..1


class Embedder(Protocol):
    """Превращает тексты в векторы (одна реализация — один размер)."""

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class KnowledgeBase(Protocol):
    """Поисковая база знаний (контракт для тестов и DI)."""

    def __len__(self) -> int: ...

    def search(self, query: str, k: int = 3) -> list[Source]: ...
