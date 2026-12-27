from dataclasses import dataclass

from app.application.catalog_views import build_restaurant_view
from app.application.delivery_location import delivery_coordinates
from app.application.services import AppServices
from app.application.views import SearchResultsView
from app.domain.delivery_eta import delivery_eta_minutes
from app.domain.dish_safety import dish_block_reason
from app.domain.models import Dish, Restaurant, UserProfile

MAXIMUM_SEARCH_LIMIT = 20


@dataclass(frozen=True)
class SearchFilters:
    dish_query: str | None = None
    cuisine: str | None = None
    veg_only: bool | None = None
    max_price_rupees: int | None = None
    min_rating: float | None = None
    max_eta_minutes: int | None = None
    min_spice_level: int | None = None
    limit: int = 5
    restaurant_name: str | None = None


def restaurant_matches(restaurant: Restaurant, filters: SearchFilters) -> bool:
    if not restaurant.is_open:
        return False
    if filters.cuisine and filters.cuisine.strip().lower() not in restaurant.cuisine.lower():
        return False
    if filters.restaurant_name and filters.restaurant_name.strip().lower() not in restaurant.name.lower():
        return False
    return filters.min_rating is None or restaurant.rating >= filters.min_rating


def dish_matches(dish: Dish, filters: SearchFilters) -> bool:
    query_words = (filters.dish_query or "").lower().split()
    if not all(word in dish.name.lower() for word in query_words):
        return False
    if filters.veg_only and dish.veg_type != "veg":
        return False
    if filters.max_price_rupees is not None and dish.price_rupees > filters.max_price_rupees:
        return False
    return filters.min_spice_level is None or dish.spice_level >= filters.min_spice_level


def search_restaurants(
    services: AppServices, profile: UserProfile, filters: SearchFilters
) -> SearchResultsView:
    with services.open_unit_of_work() as unit_of_work:
        customer = delivery_coordinates(profile, unit_of_work.catalog)
        candidates = {
            restaurant.restaurant_id: restaurant
            for restaurant in unit_of_work.catalog.restaurants_in_city(profile.city)
            if restaurant_matches(restaurant, filters)
        }
        dishes = unit_of_work.catalog.dishes_of_restaurants(list(candidates))

    safe_dishes_by_restaurant: dict[str, list[Dish]] = {}
    blocked_reasons: list[str] = []
    for dish in dishes:
        if not dish_matches(dish, filters):
            continue
        restaurant = candidates[dish.restaurant_id]
        eta_minutes = delivery_eta_minutes(
            dish.prep_minutes, (restaurant.latitude, restaurant.longitude), customer
        )
        if filters.max_eta_minutes is not None and eta_minutes > filters.max_eta_minutes:
            continue
        block_reason = dish_block_reason(profile, dish)
        if block_reason:
            blocked_reasons.append(block_reason)
        else:
            safe_dishes_by_restaurant.setdefault(dish.restaurant_id, []).append(dish)

    views = [
        build_restaurant_view(candidates[restaurant_id], safe_dishes, profile, customer)
        for restaurant_id, safe_dishes in safe_dishes_by_restaurant.items()
    ]
    views.sort(key=lambda view: (-view.rating, view.delivery_eta_minutes, view.restaurant_id))
    limit = max(1, min(filters.limit, MAXIMUM_SEARCH_LIMIT))
    return SearchResultsView(
        restaurants=views[:limit],
        blocked_match_count=len(blocked_reasons),
        blocked_reasons=sorted(set(blocked_reasons)),
    )
