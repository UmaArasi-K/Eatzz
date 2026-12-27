import uuid

from app.application.services import AppServices
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserAccount, UserProfile


def register_user(
    services: AppServices,
    *,
    email: str,
    password: str,
    name: str,
    city: str,
    address: str,
    diet: str,
    allergens: list[str],
    default_budget_rupees: int,
) -> tuple[str, UserProfile]:
    normalized_email = email.strip().lower()
    with services.open_unit_of_work() as unit_of_work:
        if unit_of_work.users.find_by_email(normalized_email):
            raise DomainError(ErrorCode.EMAIL_TAKEN, "an account with this email already exists")
        profile = UserProfile(
            user_id=uuid.uuid4().hex,
            name=name,
            city=city,
            address=address,
            latitude=None,
            longitude=None,
            diet=diet,
            allergens=sorted(set(allergens)),
            default_budget_rupees=default_budget_rupees,
        )
        password_hash = services.password_hasher.hash(password)
        unit_of_work.users.add(UserAccount(profile, normalized_email, password_hash))
        unit_of_work.commit()
    return services.token_service.issue(profile.user_id), profile
