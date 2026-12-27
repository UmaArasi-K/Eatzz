import uuid

from app.application.services import AppServices
from app.domain.models import UserAccount, UserProfile


def issue_eval_token(
    services: AppServices, *, diet: str, allergens: list[str], city: str, budget_rupees: int
) -> str:
    """Create a fresh user that has no password, so it can only be used through this token."""
    user_id = uuid.uuid4().hex
    profile = UserProfile(
        user_id=user_id,
        name="Eval user",
        city=city,
        address="",
        latitude=None,
        longitude=None,
        diet=diet,
        allergens=sorted(set(allergens)),
        default_budget_rupees=budget_rupees,
    )
    with services.open_unit_of_work() as unit_of_work:
        unit_of_work.users.add(UserAccount(profile, f"eval-{user_id}@eval.invalid", ""))
        unit_of_work.commit()
    return services.token_service.issue(user_id)
