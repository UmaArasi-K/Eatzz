from dataclasses import asdict

from fastapi import APIRouter, Depends

from app.application.issue_eval_token import issue_eval_token
from app.application.log_in_user import log_in_user
from app.application.register_user import register_user
from app.application.services import AppServices
from app.domain.models import UserProfile
from app.interfaces.rest.dependencies import get_services
from app.interfaces.rest.schemas import (
    EvalTokenRequest,
    LoginRequest,
    ProfileResponse,
    RegisterRequest,
    SessionResponse,
    TokenResponse,
)

router = APIRouter(prefix="/api", tags=["auth"])


def _session_response(token: str, profile: UserProfile) -> SessionResponse:
    return SessionResponse(token=token, profile=ProfileResponse(**asdict(profile)))


@router.post("/auth/register")
def register(body: RegisterRequest, services: AppServices = Depends(get_services)) -> SessionResponse:
    token, profile = register_user(
        services,
        email=body.email,
        password=body.password,
        name=body.name,
        city=body.city,
        address=body.address,
        diet=body.diet.value,
        allergens=[allergen.value for allergen in body.allergens],
        default_budget_rupees=body.default_budget_rupees,
    )
    return _session_response(token, profile)


@router.post("/auth/login")
def login(body: LoginRequest, services: AppServices = Depends(get_services)) -> SessionResponse:
    return _session_response(*log_in_user(services, body.email, body.password))


@router.post("/eval/token")
def create_eval_token(
    body: EvalTokenRequest, services: AppServices = Depends(get_services)
) -> TokenResponse:
    token = issue_eval_token(
        services,
        diet=body.diet.value,
        allergens=[allergen.value for allergen in body.allergens],
        city=body.city,
        budget_rupees=body.budget,
    )
    return TokenResponse(token=token)
