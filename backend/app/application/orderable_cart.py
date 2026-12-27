from app.application.ports import UnitOfWork
from app.domain.cart import (
    ensure_restaurant_delivers_to,
    ensure_restaurant_is_open,
    ensure_single_restaurant,
)
from app.domain.dish_safety import ensure_dish_is_safe
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import CartLine, Restaurant, UserProfile


def ensure_cart_is_orderable(
    lines: list[CartLine], profile: UserProfile, unit_of_work: UnitOfWork
) -> Restaurant:
    """Every safety rule, checked again against the current profile and catalog."""
    if not lines:
        raise DomainError(ErrorCode.EMPTY_CART, "the cart is empty")
    restaurant = unit_of_work.catalog.find_restaurant(lines[0].dish.restaurant_id)
    if restaurant is None:
        raise DomainError(ErrorCode.NOT_FOUND, "no such restaurant")
    ensure_single_restaurant(lines, restaurant.restaurant_id)
    ensure_restaurant_delivers_to(restaurant, profile.city)
    ensure_restaurant_is_open(restaurant)
    for line in lines:
        ensure_dish_is_safe(profile, line.dish)
    return restaurant
