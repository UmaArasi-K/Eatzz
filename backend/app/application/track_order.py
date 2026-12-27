from app.application.order_views import build_order_view
from app.application.services import AppServices
from app.application.views import OrderView
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile


def track_order(services: AppServices, profile: UserProfile, order_id: str) -> OrderView:
    with services.open_unit_of_work() as unit_of_work:
        order = unit_of_work.orders.find_for_user(order_id, profile.user_id)
    if order is None:
        raise DomainError(ErrorCode.NOT_FOUND, "no such order")
    return build_order_view(order, services.order_status_source, services.clock())
