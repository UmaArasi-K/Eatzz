from app.application.cart_views import build_cart_view
from app.application.services import AppServices
from app.application.views import CartView
from app.domain.models import UserProfile


def view_cart(services: AppServices, profile: UserProfile) -> CartView:
    with services.open_unit_of_work() as unit_of_work:
        lines = unit_of_work.carts.lines_of(profile.user_id)
        return build_cart_view(lines, profile, unit_of_work.catalog)
