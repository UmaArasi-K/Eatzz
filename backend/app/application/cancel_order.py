from dataclasses import replace

from app.application.order_views import build_order_view
from app.application.services import AppServices
from app.application.views import OrderView
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile
from app.domain.order_state_machine import ensure_cancellable


def cancel_order(services: AppServices, profile: UserProfile, order_id: str) -> OrderView:
    now = services.clock()
    with services.open_unit_of_work() as unit_of_work:
        order = unit_of_work.orders.find_for_user(order_id, profile.user_id)
        if order is None:
            raise DomainError(ErrorCode.NOT_FOUND, "no such order")
        ensure_cancellable(services.order_status_source.status_of(order, now))
        unit_of_work.orders.mark_cancelled(order_id, now)
        unit_of_work.commit()
    return build_order_view(replace(order, cancelled_at=now), services.order_status_source, now)
