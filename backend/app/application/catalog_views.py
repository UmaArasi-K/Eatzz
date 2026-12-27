from app.application.views import DishView, RestaurantView
from app.domain.delivery_eta import Coordinates, delivery_eta_minutes
from app.domain.dish_safety import dish_block_reason
from app.domain.models import Dish, Restaurant, UserProfile

MATCHING_DISHES_PER_RESTAURANT = 3


def build_dish_view(dish: Dish, profile: UserProfile) -> DishView:
    return DishView(
        dish_id=dish.dish_id,
        name=dish.name,
        restaurant_id=dish.restaurant_id,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=list(dish.allergens),
        price_rupees=dish.price_rupees,
        prep_minutes=dish.prep_minutes,
        rating=dish.rating,
        blocked_reason=dish_block_reason(profile, dish),
    )


def build_restaurant_view(
    restaurant: Restaurant, safe_dishes: list[Dish], profile: UserProfile, customer: Coordinates
) -> RestaurantView:
    """`safe_dishes` must already be filtered for this user; the best rated are shown."""
    best_dishes = sorted(safe_dishes, key=lambda dish: (-dish.rating, dish.price_rupees, dish.dish_id))
    shown_dishes = best_dishes[:MATCHING_DISHES_PER_RESTAURANT]
    longest_prep_minutes = max((dish.prep_minutes for dish in shown_dishes), default=0)
    return RestaurantView(
        restaurant_id=restaurant.restaurant_id,
        name=restaurant.name,
        city=restaurant.city,
        cuisine=restaurant.cuisine,
        rating=restaurant.rating,
        is_open=restaurant.is_open,
        price_band=restaurant.price_band,
        delivery_eta_minutes=delivery_eta_minutes(
            longest_prep_minutes, (restaurant.latitude, restaurant.longitude), customer
        ),
        matching_dishes=[build_dish_view(dish, profile) for dish in shown_dishes],
    )
