from dataclasses import asdict
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.models import Order, OrderLine
from app.infrastructure.tables import OrderRow


def _order_from_row(row: OrderRow) -> Order:
    return Order(
        order_id=row.order_id,
        user_id=row.user_id,
        restaurant_name=row.restaurant_name,
        lines=[OrderLine(**line) for line in row.lines],  # type: ignore[arg-type]
        total_rupees=row.total_rupees,
        delivery_eta_minutes=row.delivery_eta_minutes,
        placed_at=row.placed_at,
        cancelled_at=row.cancelled_at,
    )


class SqlOrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, order: Order) -> None:
        self._session.add(
            OrderRow(
                order_id=order.order_id,
                user_id=order.user_id,
                restaurant_name=order.restaurant_name,
                lines=[asdict(line) for line in order.lines],
                total_rupees=order.total_rupees,
                delivery_eta_minutes=order.delivery_eta_minutes,
                placed_at=order.placed_at,
                cancelled_at=order.cancelled_at,
            )
        )

    def find_for_user(self, order_id: str, user_id: str) -> Order | None:
        statement = select(OrderRow).where(OrderRow.order_id == order_id, OrderRow.user_id == user_id)
        row = self._session.scalar(statement)
        return _order_from_row(row) if row else None

    def list_for_user(self, user_id: str) -> list[Order]:
        statement = select(OrderRow).where(OrderRow.user_id == user_id).order_by(OrderRow.placed_at.desc())
        return [_order_from_row(row) for row in self._session.scalars(statement)]

    def mark_cancelled(self, order_id: str, cancelled_at: datetime) -> None:
        self._session.execute(
            update(OrderRow).where(OrderRow.order_id == order_id).values(cancelled_at=cancelled_at)
        )
