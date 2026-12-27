from dataclasses import asdict
from datetime import datetime
from typing import cast

from sqlalchemy import CursorResult, update
from sqlalchemy.orm import Session

from app.domain.models import Confirmation
from app.infrastructure.tables import ConfirmationRow


class SqlConfirmationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, confirmation: Confirmation) -> None:
        self._session.add(ConfirmationRow(**asdict(confirmation)))

    def find(self, confirmation_id: str) -> Confirmation | None:
        row = self._session.get(ConfirmationRow, confirmation_id)
        if row is None:
            return None
        return Confirmation(row.confirmation_id, row.user_id, row.cart_hash, row.expires_at, row.used_at)

    def consume(self, confirmation_id: str, used_at: datetime) -> bool:
        statement = (
            update(ConfirmationRow)
            .where(ConfirmationRow.confirmation_id == confirmation_id, ConfirmationRow.used_at.is_(None))
            .values(used_at=used_at)
        )
        return cast(CursorResult[tuple[()]], self._session.execute(statement)).rowcount == 1

    def invalidate_unused(self, user_id: str, invalidated_at: datetime) -> None:
        self._session.execute(
            update(ConfirmationRow)
            .where(ConfirmationRow.user_id == user_id, ConfirmationRow.used_at.is_(None))
            .values(used_at=invalidated_at)
        )
