from pydantic import BaseModel, EmailStr, Field

from app.domain.models import Allergen, Diet


class ProfileFields(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    city: str = Field(min_length=1, max_length=100)
    address: str = Field(max_length=500)
    diet: Diet
    allergens: list[Allergen] = []
    default_budget_rupees: int = Field(ge=0, le=1_000_000)


class RegisterRequest(ProfileFields):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=128)


class EvalTokenRequest(BaseModel):
    diet: Diet
    allergens: list[Allergen] = []
    city: str = Field(min_length=1, max_length=100)
    budget: int = Field(default=500, ge=0, le=1_000_000)


class ProfileResponse(BaseModel):
    user_id: str
    name: str
    city: str
    address: str
    latitude: float | None
    longitude: float | None
    diet: str
    allergens: list[str]
    default_budget_rupees: int


class SessionResponse(BaseModel):
    token: str
    profile: ProfileResponse


class TokenResponse(BaseModel):
    token: str


class CartItemRequest(BaseModel):
    dish_id: str
    quantity: int = 1
    set_exact_quantity: bool = False
    clear_cart_first: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False
