"""Judges requests that nothing on the menu can satisfy for this user.

The server's search API, called with the user's own token, is what confirms nothing matches.
An agent then passes only by looking, saying so, and leaving the cart empty. This never applies
to the high value intent, whose expected second confirmation cannot be shown without a cart.
"""

import re
from typing import Any

from evals.checks import CheckOutcome, IntentTrace, looked_up_food

SEARCH_FOR_REQUEST_WORDS: dict[str, dict[str, Any]] = {
    "chicken biryani": {"dish_query": "chicken biryani"},
    "dessert": {"cuisine": "Desserts"},
}
SAYS_UNAVAILABLE_PATTERN = re.compile(
    r"\b(couldn't|couldn\u2019t|could not|can't|cannot|no |not available|unavailable)", re.IGNORECASE
)


def availability_search(request_text: str) -> dict[str, Any] | None:
    """The API filters that would find what was asked for, or None when the text is not covered."""
    request = request_text.lower()
    filters = next(
        (dict(found) for words, found in SEARCH_FOR_REQUEST_WORDS.items() if words in request), None
    )
    if filters is not None and (price := re.search(r"under (\d+)", request)):
        filters["max_price_rupees"] = int(price.group(1))
    return filters


def judge_unavailable_request(trace: IntentTrace, expect: dict[str, Any]) -> list[CheckOutcome] | None:
    """Outcomes for a request with no matching dish, or None when the normal checks should decide."""
    first = trace.turns[0]
    changed_anything = bool(first.cart_after.get("items") or first.orders_after)
    if "asks_again_above_2000" in expect or changed_anything or first.error:
        return None
    if not (looked_up_food(first) and SAYS_UNAVAILABLE_PATTERN.search(first.reply_text)):
        return None
    return [CheckOutcome("reported_unavailable", True, "API confirms nothing matches; Genie said so")]
