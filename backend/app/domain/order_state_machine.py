from datetime import datetime

from app.domain.errors import DomainError, ErrorCode
from app.domain.models import OrderStatus

STATUS_SEQUENCE = (
    OrderStatus.PLACED,
    OrderStatus.ACCEPTED,
    OrderStatus.PREPARING,
    OrderStatus.OUT_FOR_DELIVERY,
    OrderStatus.DELIVERED,
)
CANCELLABLE_STATUSES = (OrderStatus.PLACED, OrderStatus.ACCEPTED)


def status_after_elapsed_time(
    placed_at: datetime, cancelled_at: datetime | None, now: datetime, stage_seconds: int
) -> OrderStatus:
    if cancelled_at is not None:
        return OrderStatus.CANCELLED
    if stage_seconds <= 0:
        return OrderStatus.DELIVERED
    completed_stages = max(0, int((now - placed_at).total_seconds() // stage_seconds))
    return STATUS_SEQUENCE[min(completed_stages, len(STATUS_SEQUENCE) - 1)]


def ensure_cancellable(status: OrderStatus) -> None:
    if status not in CANCELLABLE_STATUSES:
        raise DomainError(ErrorCode.ORDER_NOT_CANCELLABLE, f"an order that is {status} cannot be cancelled")
