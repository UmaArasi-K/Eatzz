from fastapi import APIRouter, Depends

from app.application.add_dish_to_cart import add_dish_to_cart
from app.application.clear_cart import clear_cart
from app.application.services import AppServices
from app.application.view_cart import view_cart
from app.application.views import CartView
from app.domain.models import UserProfile
from app.interfaces.rest.dependencies import get_current_user, get_services
from app.interfaces.rest.schemas import CartItemRequest

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("")
def read_cart(
    profile: UserProfile = Depends(get_current_user), services: AppServices = Depends(get_services)
) -> CartView:
    return view_cart(services, profile)


@router.post("/items")
def add_cart_item(
    body: CartItemRequest,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> CartView:
    return add_dish_to_cart(
        services, profile, body.dish_id, body.quantity, body.set_exact_quantity, body.clear_cart_first
    )


@router.delete("")
def delete_cart(
    profile: UserProfile = Depends(get_current_user), services: AppServices = Depends(get_services)
) -> CartView:
    return clear_cart(services, profile)
