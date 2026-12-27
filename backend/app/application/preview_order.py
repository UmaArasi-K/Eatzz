import secrets
from datetime import timedelta

from app.application.cart_views import build_cart_view
from app.application.orderable_cart import ensure_cart_is_orderable
from app.application.services import AppServices
from app.application.views import PreviewView
from app.domain.confirmation import cart_contents_hash
from app.domain.models import Confirmation, UserProfile


def preview_order(services: AppServices, profile: UserProfile) -> PreviewView:
    with services.open_unit_of_work() as unit_of_work:
        lines = unit_of_work.carts.lines_of(profile.user_id)
        ensure_cart_is_orderable(lines, profile, unit_of_work)
        confirmation = Confirmation(
            confirmation_id=secrets.token_urlsafe(24),
            user_id=profile.user_id,
            cart_hash=cart_contents_hash(lines),
            expires_at=services.clock() + timedelta(seconds=services.confirmation_ttl_seconds),
        )
        unit_of_work.confirmations.invalidate_unused(profile.user_id, services.clock())
        unit_of_work.confirmations.add(confirmation)
        unit_of_work.commit()
        cart = build_cart_view(lines, profile, unit_of_work.catalog)
    return PreviewView(
        confirmation_id=confirmation.confirmation_id,
        expires_at=confirmation.expires_at,
        cart=cart,
        requires_high_value_confirmation=cart.requires_high_value_confirmation,
    )
