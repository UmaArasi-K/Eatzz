from app.application.delivery_location import delivery_coordinates
from app.application.ports import CatalogRepository
from app.application.views import CartView, LineItemView
from app.domain.cart import cart_total_rupees, is_high_value
from app.domain.delivery_eta import delivery_eta_minutes
from app.domain.models import CartLine, Restaurant, UserProfile


def cart_delivery_eta_minutes(
    lines: list[CartLine], restaurant: Restaurant, profile: UserProfile, catalog: CatalogRepository
) -> int:
    return delivery_eta_minutes(
        max(line.dish.prep_minutes for line in lines),
        (restaurant.latitude, restaurant.longitude),
        delivery_coordinates(profile, catalog, restaurant),
    )


def build_cart_view(lines: list[CartLine], profile: UserProfile, catalog: CatalogRepository) -> CartView:
    restaurant = catalog.find_restaurant(lines[0].dish.restaurant_id) if lines else None
    total_rupees = cart_total_rupees(lines)
    return CartView(
        restaurant_id=restaurant.restaurant_id if restaurant else None,
        restaurant_name=restaurant.name if restaurant else None,
        items=[
            LineItemView(
                dish_id=line.dish.dish_id,
                name=line.dish.name,
                quantity=line.quantity,
                unit_price_rupees=line.dish.price_rupees,
                line_total_rupees=line.line_total_rupees,
            )
            for line in lines
        ],
        total_rupees=total_rupees,
        delivery_eta_minutes=(
            cart_delivery_eta_minutes(lines, restaurant, profile, catalog) if restaurant else None
        ),
        budget_rupees=profile.default_budget_rupees,
        exceeds_budget=total_rupees > profile.default_budget_rupees,
        requires_high_value_confirmation=is_high_value(total_rupees),
    )
