from app.application.cart_views import build_cart_view
from app.application.services import AppServices
from app.application.views import CartView
from app.domain.cart import (
    ensure_restaurant_delivers_to,
    ensure_restaurant_is_open,
    ensure_single_restaurant,
    ensure_valid_quantity,
)
from app.domain.dish_safety import ensure_dish_is_safe
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile


def add_dish_to_cart(
    services: AppServices,
    profile: UserProfile,
    dish_id: str,
    quantity: int = 1,
    set_exact_quantity: bool = False,
    clear_cart_first: bool = False,
) -> CartView:
    """Add to (or set) a dish's quantity; an exact quantity of 0 removes the dish."""
    removes_dish = set_exact_quantity and quantity == 0
    if not removes_dish:
        ensure_valid_quantity(quantity)
    with services.open_unit_of_work() as unit_of_work:
        dish = unit_of_work.catalog.find_dish(dish_id)
        restaurant = unit_of_work.catalog.find_restaurant(dish.restaurant_id) if dish else None
        if dish is None or restaurant is None:
            raise DomainError(ErrorCode.NOT_FOUND, "no such dish")
        lines = [] if clear_cart_first else unit_of_work.carts.lines_of(profile.user_id)
        if not removes_dish:
            ensure_dish_is_safe(profile, dish)
            ensure_restaurant_delivers_to(restaurant, profile.city)
            ensure_restaurant_is_open(restaurant)
            ensure_single_restaurant(lines, restaurant.restaurant_id)
            if not set_exact_quantity:
                quantity += sum(line.quantity for line in lines if line.dish.dish_id == dish_id)
                ensure_valid_quantity(quantity)
        unit_of_work.confirmations.invalidate_unused(profile.user_id, services.clock())
        if clear_cart_first:
            unit_of_work.carts.clear(profile.user_id)
        if removes_dish:
            unit_of_work.carts.remove(profile.user_id, dish_id)
        else:
            unit_of_work.carts.set_quantity(profile.user_id, dish_id, quantity)
        unit_of_work.commit()
        return build_cart_view(
            unit_of_work.carts.lines_of(profile.user_id), profile, unit_of_work.catalog
        )
