"""RAG: база знаний (Markdown) + эмбеддинги + поиск по косинусу."""

from app.rag.base import Embedder, KnowledgeBase, Source
from app.rag.embedder import (
    EmbeddingUnavailable,
    LlmEmbedder,
    NgramHashEmbedder,
    make_embedder,
)
from app.rag.loader import Document, load_knowledge
from app.rag.store import InMemoryKnowledgeStore

__all__ = [
    "Document",
    "Embedder",
    "EmbeddingUnavailable",
    "InMemoryKnowledgeStore",
    "KnowledgeBase",
    "LlmEmbedder",
    "NgramHashEmbedder",
    "Source",
    "load_knowledge",
    "make_embedder",
]
