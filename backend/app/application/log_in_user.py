from app.application.services import AppServices
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile


def log_in_user(services: AppServices, email: str, password: str) -> tuple[str, UserProfile]:
    with services.open_unit_of_work() as unit_of_work:
        account = unit_of_work.users.find_by_email(email.strip().lower())
    if account is None or not services.password_hasher.verify(password, account.password_hash):
        raise DomainError(ErrorCode.INVALID_CREDENTIALS, "wrong email or password")
    return services.token_service.issue(account.profile.user_id), account.profile
