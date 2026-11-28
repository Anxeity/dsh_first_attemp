"""SQLAlchemy-реализации репозиториев (заявки, каталог сортов)."""

from __future__ import annotations

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import sessionmaker

from app.models.honey import Honey
from app.models.order import Order
from app.storage.base import CreatedOrder, HoneyRecord, NewOrder

_HONEY_FIELDS = ("name", "origin", "description", "price_500", "price_1000", "color", "badge")


class SqlAlchemyOrderRepository:
    """Хранилище заявок поверх SQLAlchemy (PostgreSQL или любая СУБД)."""

    def __init__(self, engine: Engine) -> None:
        self._session_factory = sessionmaker(engine, expire_on_commit=False)

    def create(self, order: NewOrder) -> CreatedOrder:
        with self._session_factory() as session:
            db_order = Order(
                name=order.name,
                phone=order.phone,
                honey=order.honey,
                comment=order.comment,
            )
            session.add(db_order)
            session.commit()
            return CreatedOrder(id=db_order.id, created_at=db_order.created_at)

    def ping(self) -> None:
        with self._session_factory() as session:
            session.execute(text("SELECT 1"))


class SqlAlchemyHoneyRepository:
    """Хранилище каталога сортов мёда (таблица honeys)."""

    def __init__(self, engine: Engine) -> None:
        self._session_factory = sessionmaker(engine, expire_on_commit=False)

    def list(self) -> list[HoneyRecord]:
        with self._session_factory() as session:
            rows = (
                session.execute(select(Honey).order_by(Honey.price_500, Honey.name))
                .scalars()
                .all()
            )
            return [
                HoneyRecord(
                    id=row.id,
                    name=row.name,
                    origin=row.origin,
                    description=row.description,
                    price_500=row.price_500,
                    price_1000=row.price_1000,
                    color=row.color,
                    badge=row.badge,
                )
                for row in rows
            ]

    def upsert(self, records: list[HoneyRecord]) -> None:
        """Идемпотентно сохранить каталог: по id — INSERT или UPDATE.

        Без диалектных ON CONFLICT: одинаково работает на PostgreSQL
        и в SQLite in-memory (тесты).
        """
        with self._session_factory() as session:
            for record in records:
                existing = session.get(Honey, record.id)
                if existing is None:
                    session.add(
                        Honey(
                            id=record.id,
                            name=record.name,
                            origin=record.origin,
                            description=record.description,
                            price_500=record.price_500,
                            price_1000=record.price_1000,
                            color=record.color,
                            badge=record.badge,
                        )
                    )
                else:
                    for field in _HONEY_FIELDS:
                        setattr(existing, field, getattr(record, field))
            session.commit()
