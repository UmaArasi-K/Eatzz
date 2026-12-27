from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.authenticate_token import authenticate_token
from app.application.services import AppServices
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile

bearer_scheme = HTTPBearer(auto_error=False)


def get_services(request: Request) -> AppServices:
    return request.app.state.services


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None or not credentials.credentials:
        raise DomainError(ErrorCode.INVALID_CREDENTIALS, "a valid bearer token is required")
    return credentials.credentials


def get_current_user(
    token: str = Depends(get_bearer_token), services: AppServices = Depends(get_services)
) -> UserProfile:
    return authenticate_token(services, token)
