"""Загрузка базы знаний: Markdown-файлы → Document."""

import logging
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

_HEADING = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Document:
    """Документ базы знаний (заголовок + тело)."""

    title: str
    content: str


def load_knowledge(directory: str | Path) -> list[Document]:
    """Читает все *.md из каталога (сортировка по имени — детерминированно)."""
    path = Path(directory)
    if not path.is_dir():
        raise FileNotFoundError(f"каталог базы знаний не найден: {directory}")
    documents: list[Document] = []
    for file in sorted(path.glob("*.md")):
        text = file.read_text(encoding="utf-8").strip()
        if not text:
            continue
        match = _HEADING.search(text)
        title = match.group(1) if match else file.stem
        documents.append(Document(title=title, content=text))
    if not documents:
        logger.warning("база знаний пуста: в %s нет файлов *.md", directory)
    return documents
