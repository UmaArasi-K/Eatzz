import uuid

from app.application.cart_views import cart_delivery_eta_minutes
from app.application.order_views import build_order_view
from app.application.orderable_cart import ensure_cart_is_orderable
from app.application.services import AppServices
from app.application.views import OrderView
from app.domain.cart import cart_total_rupees, is_high_value
from app.domain.confirmation import ensure_confirmation_usable, invalid_confirmation_error
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import Order, OrderLine, UserProfile


def place_order(
    services: AppServices, profile: UserProfile, confirmation_id: str, confirm_high_value: bool = False
) -> OrderView:
    now = services.clock()
    with services.open_unit_of_work() as unit_of_work:
        lines = unit_of_work.carts.lines_of(profile.user_id)
        ensure_confirmation_usable(
            unit_of_work.confirmations.find(confirmation_id), profile.user_id, lines, now
        )
        restaurant = ensure_cart_is_orderable(lines, profile, unit_of_work)
        total_rupees = cart_total_rupees(lines)
        # Checked before consuming, so the same confirmation works after the user says yes again.
        if is_high_value(total_rupees) and not confirm_high_value:
            raise DomainError(
                ErrorCode.HIGH_VALUE_CONFIRMATION_REQUIRED,
                f"the total is {total_rupees} rupees; ask the user again, then set confirm_high_value=true",
            )
        if not unit_of_work.confirmations.consume(confirmation_id, now):
            raise invalid_confirmation_error()
        order = Order(
            order_id=uuid.uuid4().hex,
            user_id=profile.user_id,
            restaurant_name=restaurant.name,
            lines=[
                OrderLine(
                    line.dish.dish_id,
                    line.dish.name,
                    line.quantity,
                    line.dish.price_rupees,
                    line.line_total_rupees,
                )
                for line in lines
            ],
            total_rupees=total_rupees,
            delivery_eta_minutes=cart_delivery_eta_minutes(
                lines, restaurant, profile, unit_of_work.catalog
            ),
            placed_at=now,
        )
        unit_of_work.orders.add(order)
        # A concurrent order or cart change got there first; leaving without commit rolls back.
        if unit_of_work.carts.clear(profile.user_id) < len(lines):
            raise invalid_confirmation_error()
        unit_of_work.commit()
    return build_order_view(order, services.order_status_source, now)
