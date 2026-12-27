from dataclasses import asdict
from datetime import datetime

from app.application.ports import OrderStatusSource
from app.application.views import LineItemView, OrderView
from app.domain.models import Order


def build_order_view(order: Order, status_source: OrderStatusSource, now: datetime) -> OrderView:
    return OrderView(
        order_id=order.order_id,
        status=status_source.status_of(order, now),
        restaurant_name=order.restaurant_name,
        items=[LineItemView(**asdict(line)) for line in order.lines],
        total_rupees=order.total_rupees,
        delivery_eta_minutes=order.delivery_eta_minutes,
        placed_at=order.placed_at,
    )
