from collections.abc import Iterable

from app.domain.models import Dish


def allergen_block_reason(allergens_to_avoid: Iterable[str], dish: Dish) -> str | None:
    """Why the dish is unsafe for these allergies, or None when there is no overlap."""
    overlapping_allergens = sorted(set(allergens_to_avoid) & set(dish.allergens))
    if not overlapping_allergens:
        return None
    return f"contains {', '.join(overlapping_allergens)}"
