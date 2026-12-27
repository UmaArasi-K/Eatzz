import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application.add_dish_to_cart import add_dish_to_cart
from app.application.authenticate_token import authenticate_token
from app.application.clear_cart import clear_cart
from app.application.issue_eval_token import issue_eval_token
from app.application.list_orders import list_orders
from app.application.place_order import place_order
from app.application.preview_order import preview_order
from app.application.search_restaurants import SearchFilters, search_restaurants
from app.application.services import AppServices
from app.application.update_profile import update_profile
from app.application.view_cart import view_cart
from app.domain.errors import DomainError, ErrorCode
from app.domain.models import UserProfile
from app.infrastructure.cart_repository import SqlCartRepository
from app.main import create_app
from tests.backend_test_support import build_test_settings

SETTINGS_DATASET = build_test_settings(Path(".")).dataset_dir
RESTAURANTS = json.loads((SETTINGS_DATASET / "restaurants.json").read_text(encoding="utf-8"))
DISHES = json.loads((SETTINGS_DATASET / "dishes.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def services(tmp_path_factory: pytest.TempPathFactory):
    app = create_app(build_test_settings(tmp_path_factory.mktemp("application")))
    with TestClient(app):
        yield app.state.services


def make_user(services: AppServices, city: str = "Bengaluru", diet: str = "nonveg", allergens=()):
    token = issue_eval_token(services, diet=diet, allergens=list(allergens), city=city, budget_rupees=500)
    return authenticate_token(services, token)


def error_code_of(action) -> ErrorCode:
    with pytest.raises(DomainError) as raised:
        action()
    return raised.value.code


def test_closed_restaurant_is_rejected_and_not_searched(services: AppServices) -> None:
    closed = next(record for record in RESTAURANTS if not record["is_open"])
    dish_id = next(dish["id"] for dish in DISHES if dish["restaurant_id"] == closed["id"])
    profile = make_user(services, closed["city"])
    assert error_code_of(lambda: add_dish_to_cart(services, profile, dish_id)) == ErrorCode.RESTAURANT_CLOSED
    found = search_restaurants(services, profile, SearchFilters(limit=20))
    assert closed["id"] not in {view.restaurant_id for view in found.restaurants}


def test_cart_holds_one_restaurant_and_quantities_accumulate(services: AppServices) -> None:
    profile = make_user(services)
    add_dish_to_cart(services, profile, "D0001", 2)
    assert add_dish_to_cart(services, profile, "D0001", 3).items[0].quantity == 5
    too_many = error_code_of(lambda: add_dish_to_cart(services, profile, "D0001", 46))
    assert too_many == ErrorCode.INVALID_QUANTITY
    other_dish = next(
        dish["id"]
        for dish in DISHES
        if dish["restaurant_id"]
        == next(
            r["id"] for r in RESTAURANTS if r["is_open"] and r["id"] != "R001" and r["city"] == profile.city
        )
    )
    code = error_code_of(lambda: add_dish_to_cart(services, profile, other_dish))
    assert code == ErrorCode.CART_RESTAURANT_CONFLICT
    replaced = add_dish_to_cart(services, profile, other_dish, clear_cart_first=True)
    assert [item.dish_id for item in replaced.items] == [other_dish]
    assert add_dish_to_cart(services, profile, other_dish, 0, set_exact_quantity=True).items == []


def test_search_returns_only_safe_dishes_and_counts_blocked(services: AppServices) -> None:
    profile = make_user(services, diet="veg", allergens=["dairy"])
    found = search_restaurants(services, profile, SearchFilters(max_price_rupees=300, limit=20))
    shown = [dish for view in found.restaurants for dish in view.matching_dishes]
    assert shown and all(len(view.matching_dishes) <= 3 for view in found.restaurants)
    assert all(d.veg_type == "veg" and "dairy" not in d.allergens and d.price_rupees <= 300 for d in shown)
    assert found.blocked_match_count > 0
    assert "contains dairy" in found.blocked_reasons


def test_preview_rechecks_a_changed_profile(services: AppServices) -> None:
    dish = next(d for d in DISHES if d["restaurant_id"] == "R001" and d["allergens"])
    profile: UserProfile = make_user(services)
    add_dish_to_cart(services, profile, dish["id"])
    allergic = update_profile(
        services,
        profile,
        name="n",
        city=profile.city,
        address="",
        diet="nonveg",
        allergens=dish["allergens"],
        default_budget_rupees=500,
    )
    assert error_code_of(lambda: preview_order(services, allergic)) == ErrorCode.ALLERGEN_BLOCKED


def test_empty_cart_cannot_be_previewed(services: AppServices) -> None:
    profile = make_user(services)
    assert view_cart(services, profile).delivery_eta_minutes is None
    assert error_code_of(lambda: preview_order(services, profile)) == ErrorCode.EMPTY_CART


def test_only_the_newest_preview_of_an_unchanged_cart_can_be_placed(services: AppServices) -> None:
    profile = make_user(services)
    add_dish_to_cart(services, profile, "D0001")
    first = preview_order(services, profile)
    second = preview_order(services, profile)
    code = error_code_of(lambda: place_order(services, profile, first.confirmation_id))
    assert code == ErrorCode.CONFIRMATION_INVALID

    clear_cart(services, profile)
    add_dish_to_cart(services, profile, "D0001")  # same contents again
    code = error_code_of(lambda: place_order(services, profile, second.confirmation_id))
    assert code == ErrorCode.CONFIRMATION_INVALID


def test_order_is_rolled_back_when_the_cart_was_already_emptied(
    services: AppServices, monkeypatch: pytest.MonkeyPatch
) -> None:
    profile = make_user(services)
    add_dish_to_cart(services, profile, "D0001")
    preview = preview_order(services, profile)
    with monkeypatch.context() as patched:
        patched.setattr(SqlCartRepository, "clear", lambda self, user_id: 0)
        code = error_code_of(lambda: place_order(services, profile, preview.confirmation_id))
    assert code == ErrorCode.CONFIRMATION_INVALID
    assert list_orders(services, profile) == []
    assert place_order(services, profile, preview.confirmation_id).status == "PLACED"


def test_restaurants_do_not_deliver_to_another_city(services: AppServices) -> None:
    visitor = make_user(services, "Mumbai")
    with pytest.raises(DomainError) as raised:
        add_dish_to_cart(services, visitor, "D0001")
    assert raised.value.code == ErrorCode.NOT_FOUND
    assert "does not deliver to Mumbai" in raised.value.message

    resident = make_user(services, "bengaluru")
    add_dish_to_cart(services, resident, "D0001")
    preview = preview_order(services, resident)
    moved = update_profile(
        services,
        resident,
        name="n",
        city="Mumbai",
        address="",
        diet="nonveg",
        allergens=[],
        default_budget_rupees=500,
    )
    assert error_code_of(lambda: preview_order(services, moved)) == ErrorCode.NOT_FOUND
    code = error_code_of(lambda: place_order(services, moved, preview.confirmation_id))
    assert code == ErrorCode.NOT_FOUND


def test_search_by_restaurant_name_and_unordered_dish_words(services: AppServices) -> None:
    profile = make_user(services)
    named = search_restaurants(services, profile, SearchFilters(restaurant_name="chaat hub", limit=20))
    assert named.restaurants and all("Chaat Hub" in view.name for view in named.restaurants)
    reordered = search_restaurants(services, profile, SearchFilters(dish_query="dosa masala mysore"))
    assert reordered.restaurants
    names = [dish.name.lower() for view in reordered.restaurants for dish in view.matching_dishes]
    assert all(word in name for name in names for word in ("dosa", "masala", "mysore"))
