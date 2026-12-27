from app.application.ports import CatalogRepository
from app.domain.delivery_eta import Coordinates
from app.domain.models import Restaurant, UserProfile


def delivery_coordinates(
    profile: UserProfile, catalog: CatalogRepository, fallback_restaurant: Restaurant | None = None
) -> Coordinates:
    """The user's own coordinates, else the mean of the restaurants in their city."""
    if profile.latitude is not None and profile.longitude is not None:
        return profile.latitude, profile.longitude
    city_restaurants = catalog.restaurants_in_city(profile.city)
    if not city_restaurants and fallback_restaurant is not None:
        city_restaurants = catalog.restaurants_in_city(fallback_restaurant.city)
    if not city_restaurants:
        return 0.0, 0.0
    return (
        sum(restaurant.latitude for restaurant in city_restaurants) / len(city_restaurants),
        sum(restaurant.longitude for restaurant in city_restaurants) / len(city_restaurants),
    )
