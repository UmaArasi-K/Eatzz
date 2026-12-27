from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import UserAccount, UserProfile
from app.infrastructure.tables import UserRow


def _account_from_row(row: UserRow) -> UserAccount:
    profile = UserProfile(
        user_id=row.user_id,
        name=row.name,
        city=row.city,
        address=row.address,
        latitude=row.latitude,
        longitude=row.longitude,
        diet=row.diet,
        allergens=list(row.allergens),
        default_budget_rupees=row.default_budget_rupees,
    )
    return UserAccount(profile, row.email, row.password_hash)


class SqlUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, account: UserAccount) -> None:
        self._session.add(
            UserRow(email=account.email, password_hash=account.password_hash, **asdict(account.profile))
        )

    def find_by_id(self, user_id: str) -> UserAccount | None:
        row = self._session.get(UserRow, user_id)
        return _account_from_row(row) if row else None

    def find_by_email(self, email: str) -> UserAccount | None:
        row = self._session.scalar(select(UserRow).where(UserRow.email == email))
        return _account_from_row(row) if row else None

    def save_profile(self, profile: UserProfile) -> None:
        row = self._session.get_one(UserRow, profile.user_id)
        for field_name, value in asdict(profile).items():
            setattr(row, field_name, value)
