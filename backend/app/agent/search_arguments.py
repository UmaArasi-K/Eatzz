"""Repairs search arguments the model commonly gets wrong, so real dishes are not filtered out."""

import re
from typing import Any

CUISINE_PHRASES = {
    "south indian": "South Indian",
    "north indian": "North Indian",
    "street food": "Street Food",
    "desserts": "Desserts",
    "dessert": "Desserts",
    "sweets": "Desserts",
    "chinese": "Chinese",
    "seafood": "Seafood",
    "healthy": "Healthy",
}
WORDS_THAT_ARE_NOT_DISH_NAMES = frozenset(
    "jain veg vegetarian nonveg non food meal lunch dinner breakfast snack snacks spicy light free gluten "
    "dairy recommended recommendation best something nice dish dishes item items under without".split()
)


def repair_search_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    """Moves cuisine words into `cuisine` and drops words that never appear in a dish name."""
    repaired = {name: value for name, value in arguments.items() if value not in ("", None)}
    dish_query = str(repaired.pop("dish_query", "")).lower()
    for phrase, cuisine in CUISINE_PHRASES.items():
        if re.search(rf"\b{phrase}\b", dish_query):
            repaired["cuisine"] = cuisine
            dish_query = re.sub(rf"\b{phrase}\b", " ", dish_query)
    query_words = re.findall(r"[a-z]+", dish_query)
    dish_words = [word for word in query_words if word not in WORDS_THAT_ARE_NOT_DISH_NAMES]
    if dish_words:
        repaired["dish_query"] = " ".join(dish_words)
    return repaired
