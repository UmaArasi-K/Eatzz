"""A confirmation is single use, expires, and is bound to one user and one exact cart."""

import hashlib
import json
from datetime import datetime

from app.domain.errors import DomainError, ErrorCode
from app.domain.models import CartLine, Confirmation


def cart_contents_hash(lines: list[CartLine]) -> str:
    contents = sorted((line.dish.dish_id, line.quantity, line.dish.price_rupees) for line in lines)
    return hashlib.sha256(json.dumps(contents).encode()).hexdigest()


def invalid_confirmation_error() -> DomainError:
    return DomainError(
        ErrorCode.CONFIRMATION_INVALID,
        "the confirmation is unknown, expired, already used or the cart changed; preview the order again",
    )


def ensure_confirmation_usable(
    confirmation: Confirmation | None, user_id: str, lines: list[CartLine], now: datetime
) -> Confirmation:
    if (
        confirmation is None
        or confirmation.user_id != user_id
        or confirmation.used_at is not None
        or now >= confirmation.expires_at
        or confirmation.cart_hash != cart_contents_hash(lines)
    ):
        raise invalid_confirmation_error()
    return confirmation
