from app.application.cart_views import build_cart_view
from app.application.services import AppServices
from app.application.views import CartView
from app.domain.models import UserProfile


def clear_cart(services: AppServices, profile: UserProfile) -> CartView:
    with services.open_unit_of_work() as unit_of_work:
        unit_of_work.confirmations.invalidate_unused(profile.user_id, services.clock())
        unit_of_work.carts.clear(profile.user_id)
        unit_of_work.commit()
        return build_cart_view([], profile, unit_of_work.catalog)
