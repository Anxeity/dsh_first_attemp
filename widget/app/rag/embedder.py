"""Эмбеддеры для RAG.

LlmEmbedder       — OpenAI-совместимый POST {LLM_BASE_URL}/embeddings.
NgramHashEmbedder — локальный fallback: md5 3-грамм → вектор фиксированного
                    размера (детерминированно, офлайн, без зависимостей).
"""

import hashlib
import logging
import math
import re

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)

DEFAULT_DIM = 256


class EmbeddingUnavailable(Exception):
    """Эмбеддинги недоступны (сервер ответил ошибкой или недостижим)."""


class NgramHashEmbedder:
    """Локальный fallback-эмбеддер.

    Каждый 3-грамм текста хэшируется (md5) в позицию вектора со знаком;
    итоговый вектор нормируется по L2. Для небольших баз знаний
    (десятки чанков) даёт рабочий поиск без модели и сети.
    """

    def __init__(self, dim: int = DEFAULT_DIM, ngram: int = 3):
        if dim <= 0 or ngram < 2:
            raise ValueError("dim и ngram должны быть положительными")
        self.dim = dim
        self.ngram = ngram

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        normalized = re.sub(r"\s+", " ", text.lower()).strip()
        if len(normalized) >= self.ngram:
            grams = [
                normalized[i : i + self.ngram]
                for i in range(len(normalized) - self.ngram + 1)
            ]
        else:
            grams = [normalized] if normalized else []
        for gram in grams:
            digest = hashlib.md5(gram.encode("utf-8")).digest()
            position = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[position] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            vector[0] = 1.0
            return vector
        return [value / norm for value in vector]


class LlmEmbedder:
    """Эмбеддинги через OpenAI-совместимый сервер: POST {base}/embeddings."""

    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        self._settings = settings
        self._client = client or httpx.Client(timeout=30.0)
        self._owns_client = client is None

    def embed(self, texts: list[str]) -> list[list[float]]:
        base = self._settings.llm_base_url.rstrip("/")
        headers = {"content-type": "application/json"}
        if self._settings.llm_api_key:
            headers["authorization"] = f"Bearer {self._settings.llm_api_key}"
        try:
            response = self._client.post(
                f"{base}/embeddings",
                json={"model": self._settings.embedding_model, "input": texts},
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise EmbeddingUnavailable(
                f"не удалось связаться с LLM-сервером: {exc.__class__.__name__}"
            ) from exc
        if response.status_code >= 400:
            raise EmbeddingUnavailable(
                f"сервер эмбеддингов ответил {response.status_code}: {response.text[:200]}"
            )
        try:
            data = response.json()["data"]
            vectors = [
                item["embedding"]
                for item in sorted(data, key=lambda entry: entry.get("index", 0))
            ]
        except (ValueError, KeyError, TypeError) as exc:
            raise EmbeddingUnavailable("некорректный ответ эмбеддинг-сервера") from exc
        if len(vectors) != len(texts):
            raise EmbeddingUnavailable("число векторов не совпало с числом текстов")
        return [list(map(float, vector)) for vector in vectors]

    def close(self) -> None:
        if self._owns_client:
            self._client.close()


def make_embedder(settings: Settings) -> NgramHashEmbedder | LlmEmbedder:
    """Выбирает эмбеддер: LLM, если настроен и доступен; иначе локальный fallback.

    При недоступности LLM-эмбеддингов виджет не падает: RAG работает
    на NgramHashEmbedder (качество поиска ниже, но честнее, чем падение).
    """
    if not settings.embedding_model:
        logger.info(
            "EMBEDDING_MODEL не задан — RAG работает на локальном fallback-эмбеддере"
        )
        return NgramHashEmbedder()
    llm_embedder = LlmEmbedder(settings)
    try:
        llm_embedder.embed(["проба эмбеддингов"])
    except EmbeddingUnavailable as exc:
        logger.warning(
            "эмбеддинги LLM недоступны (%s) — переключаю RAG на локальный fallback",
            exc,
        )
        llm_embedder.close()
        return NgramHashEmbedder()
    logger.info("RAG использует эмбеддинги LLM: %s", settings.embedding_model)
    return llm_embedder
