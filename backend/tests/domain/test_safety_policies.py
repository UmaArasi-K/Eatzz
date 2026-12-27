import pytest

from app.domain.allergen_policy import allergen_block_reason
from app.domain.dietary_policy import diet_block_reason
from app.domain.dish_safety import ensure_dish_is_safe
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import Dish, UserProfile


def make_dish(veg_type: str = "veg", jain_friendly: bool = False, allergens: tuple[str, ...] = ()) -> Dish:
    return Dish("D1", "R1", "Dish", veg_type, jain_friendly, 2, allergens, 100, 10, 4.0)


@pytest.mark.parametrize(
    ("diet", "veg_type", "jain_friendly", "allowed"),
    [
        ("veg", "veg", False, True),
        ("veg", "egg", False, False),
        ("veg", "nonveg", False, False),
        ("jain", "veg", True, True),
        ("jain", "veg", False, False),
        ("eggetarian", "veg", False, True),
        ("eggetarian", "egg", False, True),
        ("eggetarian", "nonveg", False, False),
        ("nonveg", "nonveg", False, True),
        ("something-else", "veg", True, False),
    ],
)
def test_diet_rules(diet: str, veg_type: str, jain_friendly: bool, allowed: bool) -> None:
    assert (diet_block_reason(diet, make_dish(veg_type, jain_friendly)) is None) is allowed


def test_any_allergen_overlap_blocks() -> None:
    dish = make_dish(allergens=("dairy", "peanut"))
    assert allergen_block_reason(["peanut", "soy"], dish) == "contains peanut"
    assert allergen_block_reason(["soy"], dish) is None


def test_allergen_is_reported_before_diet() -> None:
    profile = UserProfile("u", "n", "Pune", "", None, None, "veg", ["egg"], 500)
    with pytest.raises(DomainError) as raised:
        ensure_dish_is_safe(profile, make_dish("egg", allergens=("egg",)))
    assert raised.value.code == ErrorCode.ALLERGEN_BLOCKED
