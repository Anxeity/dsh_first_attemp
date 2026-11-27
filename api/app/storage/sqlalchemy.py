"""SQLAlchemy-реализация репозитория заявок."""

from sqlalchemy import Engine, text
from sqlalchemy.orm import sessionmaker

from app.models.order import Order
from app.storage.base import CreatedOrder, NewOrder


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
