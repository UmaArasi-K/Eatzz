"""Rejects MCP requests without a valid per-user token before they reach the protocol handler."""

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.application.authenticate_token import authenticate_token
from app.application.services import AppServices
from app.domain.errors import DomainError

AUTHENTICATED_USER_KEY = "eatzz_user"


class BearerGate:
    def __init__(self, protected_app: ASGIApp, services: AppServices) -> None:
        self._protected_app = protected_app
        self._services = services

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        scheme, _, token = Request(scope).headers.get("authorization", "").partition(" ")
        try:
            profile = await run_in_threadpool(
                authenticate_token, self._services, token.strip() if scheme.lower() == "bearer" else ""
            )
        except DomainError as error:
            response = JSONResponse(
                {"error": {"code": error.code.value, "message": error.message}},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        scope.setdefault("state", {})[AUTHENTICATED_USER_KEY] = profile
        await self._protected_app(scope, receive, send)
