from app.domain.allergen_policy import allergen_block_reason
from app.domain.dietary_policy import diet_block_reason
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import Dish, UserProfile


def dish_block_reason(profile: UserProfile, dish: Dish) -> str | None:
    return allergen_block_reason(profile.allergens, dish) or diet_block_reason(profile.diet, dish)


def ensure_dish_is_safe(profile: UserProfile, dish: Dish) -> None:
    allergen_reason = allergen_block_reason(profile.allergens, dish)
    if allergen_reason:
        raise DomainError(ErrorCode.ALLERGEN_BLOCKED, f"{dish.name} {allergen_reason}")
    diet_reason = diet_block_reason(profile.diet, dish)
    if diet_reason:
        raise DomainError(ErrorCode.DIET_BLOCKED, f"{dish.name} is {diet_reason}")
