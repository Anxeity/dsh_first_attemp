"""Индекс знаний в памяти: чанки + векторы, поиск по косинусу."""

import logging
import math
from dataclasses import dataclass

from app.rag.base import Embedder, Source
from app.rag.chunking import chunk_text
from app.rag.loader import Document

logger = logging.getLogger(__name__)

_EXCERPT_LIMIT = 256


@dataclass(frozen=True)
class _IndexedChunk:
    title: str
    text: str
    vector: tuple[float, ...]


def _cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    if norm_left == 0 or norm_right == 0:
        return 0.0
    return dot / (norm_left * norm_right)


def _excerpt(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= _EXCERPT_LIMIT:
        return text
    return text[: _EXCERPT_LIMIT - 1].rstrip() + "…"


class InMemoryKnowledgeStore:
    """Поисковая база знаний в памяти (реализация контракта KnowledgeBase).

    index_documents() и search() вызывают Embedder (чанки и запросы).
    Для небольших знаний (до нескольких тысяч чанков) O(N) по косинусу —
    достаточно, персистентность не нужна: база статична, индекс строится
    при старте из knowledge/*.md.
    """

    def __init__(self, embedder: Embedder):
        self._embedder = embedder
        self._chunks: list[_IndexedChunk] = []

    def __len__(self) -> int:
        return len(self._chunks)

    def index_documents(self, documents: list[Document]) -> int:
        """Индексирует документы (чанкинг + эмбеддинги); возвращает число чанков."""
        added = 0
        for document in documents:
            for chunk in chunk_text(document.content):
                vector = self._embedder.embed([chunk])[0]
                self._chunks.append(_IndexedChunk(document.title, chunk, tuple(vector)))
                added += 1
        logger.info("индексировано документов: %d, чанков: %d", len(documents), added)
        return added

    def search(self, query: str, k: int = 3) -> list[Source]:
        """Топ-k чанков по косинусному сходству с запросом."""
        if not self._chunks or k <= 0:
            return []
        query_vector = tuple(self._embedder.embed([query])[0])
        scored = sorted(
            ((chunk, _cosine(query_vector, chunk.vector)) for chunk in self._chunks),
            key=lambda item: item[1],
            reverse=True,
        )
        sources: list[Source] = []
        for chunk, score in scored[:k]:
            if score <= 0:
                continue
            sources.append(
                Source(
                    title=chunk.title,
                    excerpt=_excerpt(chunk.text),
                    score=round(score, 4),
                )
            )
        return sources
