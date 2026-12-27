from dataclasses import dataclass

from app.application.ports import Clock, OrderStatusSource, PasswordHasher, TokenService, UnitOfWorkFactory


@dataclass(frozen=True)
class AppServices:
    open_unit_of_work: UnitOfWorkFactory
    password_hasher: PasswordHasher
    token_service: TokenService
    order_status_source: OrderStatusSource
    clock: Clock
    confirmation_ttl_seconds: int
