from datetime import UTC, datetime, timedelta

import pytest

from app.domain.cart import ensure_valid_quantity, is_high_value
from app.domain.confirmation import cart_contents_hash, ensure_confirmation_usable
from app.domain.delivery_eta import delivery_eta_minutes
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import CartLine, Confirmation, Dish, OrderStatus
from app.domain.order_state_machine import ensure_cancellable, status_after_elapsed_time

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
LINES = [CartLine(Dish("D1", "R1", "Dish", "veg", True, 1, (), 100, 10, 4.0), 2)]


def test_eta_is_prep_plus_three_minutes_per_km_rounded_up() -> None:
    assert delivery_eta_minutes(10, (13.0, 77.0), (13.0, 77.0)) == 10
    assert delivery_eta_minutes(10, (13.0, 77.0), (13.01, 77.0)) == 14  # 1.11 km


@pytest.mark.parametrize(
    ("elapsed_seconds", "status"),
    [
        (0, OrderStatus.PLACED),
        (30, OrderStatus.ACCEPTED),
        (60, OrderStatus.PREPARING),
        (90, OrderStatus.OUT_FOR_DELIVERY),
        (500, OrderStatus.DELIVERED),
    ],
)
def test_status_follows_elapsed_time(elapsed_seconds: int, status: OrderStatus) -> None:
    assert status_after_elapsed_time(NOW, None, NOW + timedelta(seconds=elapsed_seconds), 30) == status


def test_only_early_orders_can_be_cancelled() -> None:
    ensure_cancellable(OrderStatus.ACCEPTED)
    with pytest.raises(DomainError):
        ensure_cancellable(OrderStatus.PREPARING)


def test_high_value_is_strictly_above_2000() -> None:
    assert not is_high_value(2000)
    assert is_high_value(2001)


@pytest.mark.parametrize("quantity", [0, 51, -1])
def test_quantity_limits(quantity: int) -> None:
    with pytest.raises(DomainError) as raised:
        ensure_valid_quantity(quantity)
    assert raised.value.code == ErrorCode.INVALID_QUANTITY


@pytest.mark.parametrize(
    "confirmation",
    [
        None,
        Confirmation("c", "other-user", cart_contents_hash(LINES), NOW + timedelta(minutes=1)),
        Confirmation("c", "user", cart_contents_hash(LINES), NOW),
        Confirmation("c", "user", cart_contents_hash(LINES), NOW + timedelta(minutes=1), used_at=NOW),
        Confirmation("c", "user", "another-cart", NOW + timedelta(minutes=1)),
    ],
)
def test_unusable_confirmations(confirmation: Confirmation | None) -> None:
    with pytest.raises(DomainError) as raised:
        ensure_confirmation_usable(confirmation, "user", LINES, NOW)
    assert raised.value.code == ErrorCode.CONFIRMATION_INVALID
