"""Flags rupee amounts in a reply that neither a tool result nor the user supplied."""

import re
from collections.abc import Iterable
from typing import Any

GROUNDING_WARNING_PREFIX = "Unverified amount:"

_NUMBER = r"(\d[\d,]*(?:\.\d+)?)"
_RUPEE_PATTERNS = (
    re.compile(rf"(?:\u20b9|\bRs\.?|\bINR)\s*{_NUMBER}", re.IGNORECASE),
    re.compile(rf"{_NUMBER}\s*(?:rupees\b|rs\b|INR\b|/-)", re.IGNORECASE),
)


def _to_amount(number_text: str) -> float:
    return float(number_text.replace(",", ""))


def rupee_amounts_in_reply(reply_text: str) -> set[float]:
    return {_to_amount(found) for pattern in _RUPEE_PATTERNS for found in pattern.findall(reply_text)}


def numbers_stated_by_user(message: str) -> set[float]:
    return {_to_amount(found) for found in re.findall(_NUMBER, message)}


def rupee_amounts_in_payload(payload: Any) -> set[float]:
    """All values stored under keys ending in `_rupees`, at any depth."""
    amounts: set[float] = set()
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key.endswith("_rupees") and isinstance(value, int | float):
                amounts.add(float(value))
            else:
                amounts |= rupee_amounts_in_payload(value)
    elif isinstance(payload, list):
        for element in payload:
            amounts |= rupee_amounts_in_payload(element)
    return amounts


def ungrounded_amounts(reply_text: str, known_amounts: Iterable[float]) -> list[float]:
    return sorted(rupee_amounts_in_reply(reply_text) - set(known_amounts))


def grounding_warning(amounts: list[float]) -> str:
    listed = ", ".join(f"\u20b9{amount:g}" for amount in amounts)
    return (
        f"\n\n{GROUNDING_WARNING_PREFIX} {listed} did not come from the menu or your cart. "
        "Please rely on the cart preview."
    )
