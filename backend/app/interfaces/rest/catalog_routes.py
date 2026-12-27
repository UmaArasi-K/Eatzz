from fastapi import APIRouter, Depends

from app.application.get_menu import get_menu
from app.application.list_cities import list_cities
from app.application.search_restaurants import SearchFilters, search_restaurants
from app.application.services import AppServices
from app.application.views import MenuView, SearchResultsView
from app.domain.models import UserProfile
from app.interfaces.rest.dependencies import get_current_user, get_services

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/cities")
def read_cities(services: AppServices = Depends(get_services)) -> list[str]:
    return list_cities(services)


@router.get("/restaurants")
def read_restaurants(
    filters: SearchFilters = Depends(),
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> SearchResultsView:
    return search_restaurants(services, profile, filters)


@router.get("/restaurants/{restaurant_id}/menu")
def read_menu(
    restaurant_id: str,
    profile: UserProfile = Depends(get_current_user),
    services: AppServices = Depends(get_services),
) -> MenuView:
    return get_menu(services, profile, restaurant_id)
