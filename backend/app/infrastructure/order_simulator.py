from datetime import datetime

from app.domain.models import Order, OrderStatus
from app.domain.order_state_machine import status_after_elapsed_time


class TimeBasedOrderSimulator:
    """Pretends the kitchen and rider move the order one step every `stage_seconds`."""

    def __init__(self, stage_seconds: int) -> None:
        self._stage_seconds = stage_seconds

    def status_of(self, order: Order, now: datetime) -> OrderStatus:
        return status_after_elapsed_time(order.placed_at, order.cancelled_at, now, self._stage_seconds)
