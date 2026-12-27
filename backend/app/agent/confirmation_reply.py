"""Strict reading of the user's answer to "shall I place this order?"."""

import re

AFFIRMATIVE_REPLIES = frozenset(
    {
        "y",
        "yes",
        "yeah",
        "yep",
        "yes please",
        "yes confirm",
        "yes confirmed",
        "yes place it",
        "yes place order",
        "yes place the order",
        "yes order it",
        "yes go ahead",
        "yes confirm order",
        "yes confirm the order",
        "confirm",
        "confirmed",
        "confirm order",
        "confirm the order",
        "go ahead",
        "place it",
        "place order",
        "place the order",
    }
)

NEGATIVE_REPLIES = frozenset(
    {"n", "no", "nope", "no thanks", "no thank you", "stop", "dont", "do not order", "dont order",
        "cancel", "cancel it", "cancel order", "cancel the order"}
)


def _normalise_reply(message: str) -> str:
    without_punctuation = re.sub(r"[.!,'\u2019]", "", message.lower())
    return " ".join(without_punctuation.split())


def is_affirmative(message: str) -> bool:
    """True only when the whole message is a plain yes. "yes but ..." is not a yes."""
    return _normalise_reply(message) in AFFIRMATIVE_REPLIES


def is_negative(message: str) -> bool:
    return _normalise_reply(message) in NEGATIVE_REPLIES
