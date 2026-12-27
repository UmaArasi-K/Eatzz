"""Public demo logins listed in the README, so reviewers can try the app without registering."""

from typing import Any

from app.application.register_user import register_user
from app.application.services import AppServices
from app.domain.errors import DomainError, ErrorCode

DEMO_ACCOUNTS: tuple[dict[str, Any], ...] = (
    {
        "email": "demo.veg@eatzz.app",
        "name": "Demo Veg",
        "city": "Bengaluru",
        "address": "Demo address, Bengaluru",
        "diet": "veg",
        "allergens": ["peanut"],
        "default_budget_rupees": 500,
    },
    {
        "email": "demo.nonveg@eatzz.app",
        "name": "Demo Nonveg",
        "city": "Mumbai",
        "address": "Demo address, Mumbai",
        "diet": "nonveg",
        "allergens": [],
        "default_budget_rupees": 800,
    },
)


def ensure_demo_accounts(services: AppServices, password: str) -> None:
    """Create whichever demo account is missing; existing ones are left as they are."""
    for demo_account in DEMO_ACCOUNTS:
        try:
            register_user(services, password=password, **demo_account)
        except DomainError as error:
            if error.code != ErrorCode.EMAIL_TAKEN:
                raise
