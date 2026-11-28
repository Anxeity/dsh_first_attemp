"""ORM-модель: каталог сортов мёда."""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.order import Base


class Honey(Base):
    """Сорт мёда (каталог для формы заказа и MCP-инструментов).

    Сид-данные — миграция 0002 (данные из web/src/lib/content.ts);
    это источник цен/сортов для заказов (форма, MCP, LLM).
    """

    __tablename__ = "honeys"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    origin: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    price_500: Mapped[int] = mapped_column(Integer)
    price_1000: Mapped[int] = mapped_column(Integer)
    color: Mapped[str] = mapped_column(String(7))
    badge: Mapped[str | None] = mapped_column(String(50), nullable=True)