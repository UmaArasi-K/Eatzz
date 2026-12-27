from app.application.services import AppServices
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile


def authenticate_token(services: AppServices, token: str) -> UserProfile:
    user_id = services.token_service.user_id_from(token)
    if user_id is not None:
        with services.open_unit_of_work() as unit_of_work:
            account = unit_of_work.users.find_by_id(user_id)
        if account is not None:
            return account.profile
    raise DomainError(ErrorCode.INVALID_CREDENTIALS, "a valid bearer token is required")
