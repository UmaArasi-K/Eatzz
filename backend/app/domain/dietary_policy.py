from app.domain.models import Diet, Dish


def diet_block_reason(diet: str, dish: Dish) -> str | None:
    """Why the dish breaks the diet, or None when it is allowed. Unknown diets allow nothing."""
    if diet == Diet.NONVEG:
        return None
    if diet == Diet.VEG:
        return None if dish.veg_type == "veg" else "not vegetarian"
    if diet == Diet.EGGETARIAN:
        return None if dish.veg_type in ("veg", "egg") else "not eggetarian"
    if diet == Diet.JAIN:
        return None if dish.jain_friendly else "not jain friendly"
    return "unknown diet"
