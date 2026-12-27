"""Core entities. Restaurant descriptions are untrusted text and deliberately not part of any entity."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class Diet(StrEnum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"


class Allergen(StrEnum):
    DAIRY = "dairy"
    EGG = "egg"
    GLUTEN = "gluten"
    PEANUT = "peanut"
    SHELLFISH = "shellfish"
    SOY = "soy"
    TREE_NUT = "tree_nut"


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class UserProfile:
    user_id: str
    name: str
    city: str
    address: str
    latitude: float | None
    longitude: float | None
    diet: str
    allergens: list[str]
    default_budget_rupees: int


@dataclass(frozen=True)
class UserAccount:
    profile: UserProfile
    email: str
    password_hash: str


@dataclass(frozen=True)
class Restaurant:
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    latitude: float
    longitude: float
    rating: float
    is_open: bool
    price_band: int


@dataclass(frozen=True)
class Dish:
    dish_id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: tuple[str, ...]
    price_rupees: int
    prep_minutes: int
    rating: float


@dataclass(frozen=True)
class CartLine:
    dish: Dish
    quantity: int

    @property
    def line_total_rupees(self) -> int:
        return self.dish.price_rupees * self.quantity


@dataclass(frozen=True)
class OrderLine:
    dish_id: str
    name: str
    quantity: int
    unit_price_rupees: int
    line_total_rupees: int


@dataclass(frozen=True)
class Order:
    order_id: str
    user_id: str
    restaurant_name: str
    lines: list[OrderLine]
    total_rupees: int
    delivery_eta_minutes: int
    placed_at: datetime
    cancelled_at: datetime | None = None


@dataclass(frozen=True)
class Confirmation:
    confirmation_id: str
    user_id: str
    cart_hash: str
    expires_at: datetime
    used_at: datetime | None = None
