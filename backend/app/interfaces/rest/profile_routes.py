from dataclasses import asdict

from fastapi import APIRouter, Depends

from app.application.services import AppServices
from app.application.update_profile import update_profile
from app.domain.models import UserProfile
from app.interfaces.rest.dependencies import get_current_user, get_services
from app.interfaces.rest.schemas import ProfileFields, ProfileResponse

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
def read_profile(profile: UserProfile = Depends(get_current_user)) -> ProfileResponse:
    return ProfileResponse(**asdict(profile))


@router.put("")
def replace_profile(
    body: ProfileFields,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> ProfileResponse:
    updated_profile = update_profile(
        services,
        profile,
        name=body.name,
        city=body.city,
        address=body.address,
        diet=body.diet.value,
        allergens=[allergen.value for allergen in body.allergens],
        default_budget_rupees=body.default_budget_rupees,
    )
    return ProfileResponse(**asdict(updated_profile))
