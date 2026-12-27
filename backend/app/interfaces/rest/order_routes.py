from fastapi import APIRouter, Depends

from app.application.cancel_order import cancel_order
from app.application.list_orders import list_orders
from app.application.place_order import place_order
from app.application.preview_order import preview_order
from app.application.services import AppServices
from app.application.track_order import track_order
from app.application.views import OrderView, PreviewView
from app.domain.models import UserProfile
from app.interfaces.rest.dependencies import get_current_user, get_services
from app.interfaces.rest.schemas import PlaceOrderRequest

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("/preview")
def create_preview(
    profile: UserProfile = Depends(get_current_user), services: AppServices = Depends(get_services)
) -> PreviewView:
    return preview_order(services, profile)


@router.post("")
def create_order(
    body: PlaceOrderRequest,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> OrderView:
    return place_order(services, profile, body.confirmation_id, body.confirm_high_value)


@router.get("")
def read_orders(
    profile: UserProfile = Depends(get_current_user), services: AppServices = Depends(get_services)
) -> list[OrderView]:
    return list_orders(services, profile)


@router.get("/{order_id}")
def read_order(
    order_id: str,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> OrderView:
    return track_order(services, profile, order_id)


@router.post("/{order_id}/cancel")
def create_cancellation(
    order_id: str,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> OrderView:
    return cancel_order(services, profile, order_id)
