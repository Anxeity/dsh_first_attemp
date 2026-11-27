"""Разбивка текста на чанки для RAG.

Детерминированно, без внешних зависимостей: один и тот же текст
даёт одни и те же чанки. Абзацы сохраняются целыми, где возможно;
слишком длинные куски режутся с перекрытием (overlap).
"""

import re

DEFAULT_CHUNK_SIZE = 400  # целевой размер чанка, символов
DEFAULT_CHUNK_OVERLAP = 60  # перекрытие соседних чанков, символов

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+")


def chunk_text(
    text: str,
    size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Разбивает текст на фрагменты целевого размера `size`."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("нужно 0 < size, 0 <= overlap < size")

    text = text.strip()
    if not text:
        return []

    chunks: list[str] = []
    current = ""
    for unit in _split_units(text, size):
        if len(unit) > size:
            if current:
                chunks.append(current.strip())
                current = ""
            chunks.extend(_hard_split(unit, size, overlap))
            continue
        if current and len(current) + len(unit) + 1 > size:
            chunks.append(current.strip())
            current = unit
        else:
            current = f"{current} {unit}".strip()
    if current.strip():
        chunks.append(current.strip())
    return [chunk for chunk in chunks if chunk]


def _split_units(text: str, size: int) -> list[str]:
    """Абзацы; абзац длиннее `size` — по предложениям."""
    units: list[str] = []
    for raw in re.split(r"\n\s*\n", text):
        paragraph = " ".join(raw.split())
        if not paragraph:
            continue
        if len(paragraph) <= size:
            units.append(paragraph)
            continue
        units.extend(_pack_sentences(paragraph, size))
    return units


def _pack_sentences(paragraph: str, size: int) -> list[str]:
    """Набивает предложения в блоки не длиннее `size`."""
    units: list[str] = []
    current = ""
    for sentence in _SENTENCE_SPLIT.split(paragraph):
        sentence = sentence.strip()
        if not sentence:
            continue
        if current and len(current) + len(sentence) + 1 > size:
            units.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        units.append(current)
    return units


def _hard_split(text: str, size: int, overlap: int) -> list[str]:
    """Жёсткая резка длинного куска: шаги `size - overlap`."""
    step = size - overlap
    parts: list[str] = []
    start = 0
    while start < len(text):
        part = text[start : start + size]
        parts.append(part)
        if start + size >= len(text):
            break
        start += step
    return [part for part in parts if part.strip()]
