from app.application.catalog_views import build_dish_view, build_restaurant_view
from app.application.delivery_location import delivery_coordinates
from app.application.services import AppServices
from app.application.views import MenuView
from app.domain.dish_safety import dish_block_reason
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile


def get_menu(services: AppServices, profile: UserProfile, restaurant_id: str) -> MenuView:
    with services.open_unit_of_work() as unit_of_work:
        restaurant = unit_of_work.catalog.find_restaurant(restaurant_id)
        if restaurant is None:
            raise DomainError(ErrorCode.NOT_FOUND, "no such restaurant")
        customer = delivery_coordinates(profile, unit_of_work.catalog, restaurant)
        dishes = unit_of_work.catalog.dishes_of_restaurants([restaurant_id])
    safe_dishes = [dish for dish in dishes if not dish_block_reason(profile, dish)]
    return MenuView(
        restaurant=build_restaurant_view(restaurant, safe_dishes, profile, customer),
        dishes=[build_dish_view(dish, profile) for dish in dishes],
    )
