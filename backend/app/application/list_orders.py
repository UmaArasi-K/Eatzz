from app.application.order_views import build_order_view
from app.application.services import AppServices
from app.application.views import OrderView
from app.domain.models import UserProfile


def list_orders(services: AppServices, profile: UserProfile) -> list[OrderView]:
    with services.open_unit_of_work() as unit_of_work:
        orders = unit_of_work.orders.list_for_user(profile.user_id)
    now = services.clock()
    return [build_order_view(order, services.order_status_source, now) for order in orders]
