from typing import cast

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.orm import Session

from app.domain.models import CartLine
from app.infrastructure.catalog_repository import dish_from_row
from app.infrastructure.tables import CartItemRow, DishRow


class SqlCartRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def lines_of(self, user_id: str) -> list[CartLine]:
        statement = (
            select(CartItemRow, DishRow)
            .join(DishRow, DishRow.dish_id == CartItemRow.dish_id)
            .where(CartItemRow.user_id == user_id)
            .order_by(CartItemRow.dish_id)
        )
        rows = self._session.execute(statement)
        return [CartLine(dish_from_row(dish), item.quantity) for item, dish in rows]

    def set_quantity(self, user_id: str, dish_id: str, quantity: int) -> None:
        self._session.merge(CartItemRow(user_id=user_id, dish_id=dish_id, quantity=quantity))
        self._session.flush()

    def remove(self, user_id: str, dish_id: str) -> None:
        self._session.execute(
            delete(CartItemRow).where(CartItemRow.user_id == user_id, CartItemRow.dish_id == dish_id)
        )

    def clear(self, user_id: str) -> int:
        statement = delete(CartItemRow).where(CartItemRow.user_id == user_id)
        return cast(CursorResult[tuple[()]], self._session.execute(statement)).rowcount
