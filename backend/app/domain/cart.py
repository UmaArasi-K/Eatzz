"""Rules of a cart that holds dishes from one restaurant."""

from app.domain.errors import DomainError, ErrorCode
from app.domain.models import CartLine, Restaurant

MINIMUM_QUANTITY = 1
MAXIMUM_QUANTITY = 50
HIGH_VALUE_THRESHOLD_RUPEES = 2000


def ensure_valid_quantity(quantity: int) -> None:
    if not MINIMUM_QUANTITY <= quantity <= MAXIMUM_QUANTITY:
        raise DomainError(
            ErrorCode.INVALID_QUANTITY, f"quantity must be {MINIMUM_QUANTITY} to {MAXIMUM_QUANTITY}"
        )


def ensure_restaurant_is_open(restaurant: Restaurant) -> None:
    if not restaurant.is_open:
        raise DomainError(ErrorCode.RESTAURANT_CLOSED, f"{restaurant.name} is closed")


def ensure_restaurant_delivers_to(restaurant: Restaurant, city: str) -> None:
    if restaurant.city.casefold() != city.strip().casefold():
        raise DomainError(ErrorCode.NOT_FOUND, f"{restaurant.name} does not deliver to {city}")


def ensure_single_restaurant(lines: list[CartLine], restaurant_id: str) -> None:
    if any(line.dish.restaurant_id != restaurant_id for line in lines):
        raise DomainError(
            ErrorCode.CART_RESTAURANT_CONFLICT,
            "the cart holds another restaurant's dishes; set clear_cart_first=true to replace it",
        )


def cart_total_rupees(lines: list[CartLine]) -> int:
    return sum(line.line_total_rupees for line in lines)


def is_high_value(total_rupees: int) -> bool:
    return total_rupees > HIGH_VALUE_THRESHOLD_RUPEES
