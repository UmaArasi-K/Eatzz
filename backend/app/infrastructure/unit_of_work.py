from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.application.ports import (
    CartRepository,
    CatalogRepository,
    ConfirmationRepository,
    OrderRepository,
    UnitOfWork,
    UserRepository,
)
from app.infrastructure.cart_repository import SqlCartRepository
from app.infrastructure.catalog_repository import SqlCatalogRepository
from app.infrastructure.confirmation_repository import SqlConfirmationRepository
from app.infrastructure.order_repository import SqlOrderRepository
from app.infrastructure.user_repository import SqlUserRepository


class SqlUnitOfWork:
    def __init__(self, session: Session) -> None:
        self._session = session
        self.users: UserRepository = SqlUserRepository(session)
        self.catalog: CatalogRepository = SqlCatalogRepository(session)
        self.carts: CartRepository = SqlCartRepository(session)
        self.orders: OrderRepository = SqlOrderRepository(session)
        self.confirmations: ConfirmationRepository = SqlConfirmationRepository(session)

    def commit(self) -> None:
        self._session.commit()


class SqlUnitOfWorkFactory:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @contextmanager
    def __call__(self) -> Iterator[UnitOfWork]:
        with Session(self._engine) as session:
            yield SqlUnitOfWork(session)
