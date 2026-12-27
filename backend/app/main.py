"""Composition root: wires infrastructure into the use cases and exposes REST, MCP, chat and the UI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI

from app.application.ensure_demo_accounts import ensure_demo_accounts
from app.application.ports import Clock
from app.application.services import AppServices
from app.config import Settings, get_settings
from app.infrastructure.database import create_database_engine
from app.infrastructure.dataset_seeder import seed_catalog_if_empty
from app.infrastructure.jwt_tokens import JwtTokenService
from app.infrastructure.order_simulator import TimeBasedOrderSimulator
from app.infrastructure.password_hashing import Argon2PasswordHasher
from app.infrastructure.tables import Base
from app.infrastructure.unit_of_work import SqlUnitOfWorkFactory
from app.interfaces.chat.router import router as chat_router
from app.interfaces.mcp.mounting import build_mcp_route
from app.interfaces.mcp.server import build_mcp_server
from app.interfaces.rest import auth_routes, cart_routes, catalog_routes, order_routes, profile_routes
from app.interfaces.rest.error_handlers import register_error_handlers
from app.interfaces.rest.frontend_routes import register_frontend_routes


def utc_now() -> datetime:
    return datetime.now(UTC)


def create_app(settings: Settings | None = None, clock: Clock = utc_now) -> FastAPI:
    settings = settings or get_settings()
    engine = create_database_engine(settings.database_url)
    services = AppServices(
        open_unit_of_work=SqlUnitOfWorkFactory(engine),
        password_hasher=Argon2PasswordHasher(),
        token_service=JwtTokenService(settings.jwt_secret, settings.access_token_ttl_minutes),
        order_status_source=TimeBasedOrderSimulator(settings.order_stage_seconds),
        clock=clock,
        confirmation_ttl_seconds=settings.confirmation_ttl_seconds,
    )
    mcp_server = build_mcp_server(services)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(engine)
        seed_catalog_if_empty(engine, settings.dataset_dir)
        ensure_demo_accounts(services, settings.demo_user_password)
        async with mcp_server.session_manager.run():
            yield
        engine.dispose()

    app = FastAPI(title="Eatzz", lifespan=lifespan)
    app.state.services = services
    register_error_handlers(app)
    for routes_module in (auth_routes, profile_routes, catalog_routes, cart_routes, order_routes):
        app.include_router(routes_module.router)
    app.include_router(chat_router)
    app.router.routes.append(build_mcp_route(mcp_server, services))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    if settings.frontend_dist_dir.is_dir():
        register_frontend_routes(app, settings.frontend_dist_dir)
    return app


app = create_app()
