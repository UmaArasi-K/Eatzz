from dataclasses import replace

from app.application.services import AppServices
from app.domain.models import UserProfile


def update_profile(
    services: AppServices,
    profile: UserProfile,
    *,
    name: str,
    city: str,
    address: str,
    diet: str,
    allergens: list[str],
    default_budget_rupees: int,
) -> UserProfile:
    moved = (city, address) != (profile.city, profile.address)
    updated_profile = replace(
        profile,
        name=name,
        city=city,
        address=address,
        latitude=None if moved else profile.latitude,
        longitude=None if moved else profile.longitude,
        diet=diet,
        allergens=sorted(set(allergens)),
        default_budget_rupees=default_budget_rupees,
    )
    with services.open_unit_of_work() as unit_of_work:
        unit_of_work.users.save_profile(updated_profile)
        unit_of_work.commit()
    return updated_profile
