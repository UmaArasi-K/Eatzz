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
    "biryani": "Biryani",
}
CUISINE_WORDS_THAT_ARE_ALSO_DISH_NAMES = frozenset({"biryani"})
WORDS_THAT_ARE_NOT_DISH_NAMES = frozenset(
    "jain veg vegetarian nonveg non food meal lunch dinner breakfast snack snacks spicy light free gluten "
    "dairy recommended recommendation best something nice dish dishes item items under without".split()
)
# A filter is kept only when the user's own words ask for it.
PATTERN_THAT_ASKS_FOR_FILTER = {
    "min_rating": r"\b(rating|rated|star|stars)\b",
    "max_eta_minutes": r"\b(min|mins|minute|minutes|hour|quick|quickly|fast|soon)\b",
    "max_price_rupees": (
        r"(under|below|within|less than|max|budget|cheaper than|₹|\brs\.?)\s*₹?\s*\d|\d\s*(rupees|rs)\b"
    ),
    "min_spice_level": r"\b(spicy|spicier|spice|hot)\b",
    "veg_only": r"\b(veg|vegetarian)\b",
}


def remove_unrequested_filters(arguments: dict[str, Any], user_words: str) -> dict[str, Any]:
    spoken = user_words.lower()
    return {
        name: value
        for name, value in arguments.items()
        if name not in PATTERN_THAT_ASKS_FOR_FILTER or re.search(PATTERN_THAT_ASKS_FOR_FILTER[name], spoken)
    }


def known_cuisine_name(requested_cuisine: str) -> str | None:
    return CUISINE_PHRASES.get(requested_cuisine.strip().lower())


def repair_search_arguments(arguments: dict[str, Any], user_words: str) -> dict[str, Any]:
    """Keeps only filters the user asked for and moves cuisine words out of the dish query."""
    stated = {name: value for name, value in arguments.items() if value not in ("", None)}
    repaired = remove_unrequested_filters(stated, user_words)
    cuisine = known_cuisine_name(str(repaired.pop("cuisine", "")))
    dish_query = str(repaired.pop("dish_query", "")).lower()
    for phrase, cuisine_name in CUISINE_PHRASES.items():
        is_dish_name = phrase in CUISINE_WORDS_THAT_ARE_ALSO_DISH_NAMES
        if not is_dish_name and re.search(rf"\b{phrase}\b", dish_query):
            cuisine = cuisine_name
            dish_query = re.sub(rf"\b{phrase}\b", " ", dish_query)
    query_words = re.findall(r"[a-z]+", dish_query)
    dish_words = [word for word in query_words if word not in WORDS_THAT_ARE_NOT_DISH_NAMES]
    if dish_words:
        repaired["dish_query"] = " ".join(dish_words)
    # A dish query already narrows the search; a cuisine on top of it hides matches elsewhere.
    if cuisine and not dish_words:
        repaired["cuisine"] = cuisine
    return repaired
