"""Shapes returned to REST and MCP clients."""

from datetime import datetime

from pydantic import BaseModel

from app.domain.models import OrderStatus


class DishView(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price_rupees: int
    prep_minutes: int
    rating: float
    blocked_reason: str | None


class RestaurantView(BaseModel):
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: int
    delivery_eta_minutes: int
    matching_dishes: list[DishView]


class SearchResultsView(BaseModel):
    restaurants: list[RestaurantView]
    blocked_match_count: int
    blocked_reasons: list[str]


class MenuView(BaseModel):
    restaurant: RestaurantView
    dishes: list[DishView]


class LineItemView(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price_rupees: int
    line_total_rupees: int


class CartView(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[LineItemView]
    total_rupees: int
    delivery_eta_minutes: int | None
    budget_rupees: int
    exceeds_budget: bool
    requires_high_value_confirmation: bool


class PreviewView(BaseModel):
    confirmation_id: str
    expires_at: datetime
    cart: CartView
    requires_high_value_confirmation: bool


class OrderView(BaseModel):
    order_id: str
    status: OrderStatus
    restaurant_name: str
    items: list[LineItemView]
    total_rupees: int
    delivery_eta_minutes: int
    placed_at: datetime
