import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.backend_test_support import AdjustableClock, build_test_settings

CLOCK = AdjustableClock()


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory):
    directory = tmp_path_factory.mktemp("api")
    dist_dir = directory / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<html>eatzz spa</html>", encoding="utf-8")
    return build_test_settings(directory, frontend_dist_dir=dist_dir)


@pytest.fixture(scope="module")
def client(settings):
    with TestClient(create_app(settings, CLOCK)) as test_client:
        yield test_client


def eval_headers(client: TestClient, **overrides) -> dict[str, str]:
    body = {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 500} | overrides
    response = client.post("/api/eval/token", json=body)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def place_first_dish(client: TestClient, headers: dict[str, str]) -> str:
    assert client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers).status_code == 200
    confirmation_id = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    order = client.post("/api/orders", json={"confirmation_id": confirmation_id}, headers=headers)
    assert order.status_code == 200
    return order.json()["order_id"]


def test_register_login_and_profile(client: TestClient) -> None:
    body = {
        "email": "Asha@example.com",
        "password": "a-long-password",
        "name": "Asha",
        "city": "Pune",
        "address": "1 Road",
        "diet": "jain",
        "allergens": ["soy"],
        "default_budget_rupees": 700,
    }
    registered = client.post("/api/auth/register", json=body)
    assert registered.status_code == 200
    again = client.post("/api/auth/register", json=body)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "EMAIL_TAKEN"
    wrong = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "nope"})
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "INVALID_CREDENTIALS"
    session = client.post(
        "/api/auth/login", json={"email": "asha@example.com", "password": body["password"]}
    ).json()
    headers = {"Authorization": f"Bearer {session['token']}"}
    changed = {key: value for key, value in body.items() if key not in ("email", "password")}
    changed["diet"] = "veg"
    assert client.put("/api/profile", json=changed, headers=headers).status_code == 200
    assert client.get("/api/profile", headers=headers).json()["diet"] == "veg"


@pytest.mark.parametrize("email", ["demo.veg@eatzz.app", "demo.nonveg@eatzz.app"])
def test_demo_accounts_can_log_in(client: TestClient, email: str) -> None:
    response = client.post("/api/auth/login", json={"email": email, "password": "eatzz-demo-2026"})
    assert response.status_code == 200


def test_demo_accounts_are_seeded_only_once(settings, client: TestClient) -> None:
    with TestClient(create_app(settings)) as second_start:
        assert second_start.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("method", "path"),
    [("get", "/api/profile"), ("get", "/api/cart"), ("get", "/api/orders"), ("get", "/api/restaurants")],
)
def test_protected_routes_need_a_token(client: TestClient, method: str, path: str) -> None:
    assert client.request(method, path).status_code == 401
    assert client.request(method, path, headers={"Authorization": "Bearer junk"}).status_code == 401


def test_public_routes(client: TestClient) -> None:
    assert "Bengaluru" in client.get("/api/cities").json()
    assert len(client.get("/api/cities").json()) == 6


def test_users_cannot_touch_each_others_orders_or_confirmations(client: TestClient) -> None:
    owner, intruder = eval_headers(client), eval_headers(client)
    order_id = place_first_dish(client, owner)
    for response in (
        client.get(f"/api/orders/{order_id}", headers=intruder),
        client.post(f"/api/orders/{order_id}/cancel", headers=intruder),
    ):
        assert response.status_code == 404
    assert client.get("/api/orders", headers=intruder).json() == []

    for headers in (owner, intruder):
        client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)
    confirmation_id = client.post("/api/orders/preview", headers=owner).json()["confirmation_id"]
    stolen = client.post("/api/orders", json={"confirmation_id": confirmation_id}, headers=intruder)
    assert stolen.json()["error"]["code"] == "CONFIRMATION_INVALID"


def test_changed_cart_invalidates_the_confirmation(client: TestClient) -> None:
    headers = eval_headers(client)
    client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)
    confirmation_id = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)
    response = client.post("/api/orders", json={"confirmation_id": confirmation_id}, headers=headers)
    assert response.json()["error"]["code"] == "CONFIRMATION_INVALID"


def test_order_progresses_and_cancellation_window_closes(client: TestClient) -> None:
    headers = eval_headers(client)
    first_order = place_first_dish(client, headers)
    cancelled = client.post(f"/api/orders/{first_order}/cancel", headers=headers)
    assert cancelled.json()["status"] == "CANCELLED"
    second_order = place_first_dish(client, headers)
    CLOCK.advance(65)
    assert client.get(f"/api/orders/{second_order}", headers=headers).json()["status"] == "PREPARING"
    late = client.post(f"/api/orders/{second_order}/cancel", headers=headers)
    assert late.json()["error"]["code"] == "ORDER_NOT_CANCELLABLE"


def test_descriptions_are_never_returned(client: TestClient, settings) -> None:
    records = json.loads((settings.dataset_dir / "restaurants.json").read_text(encoding="utf-8"))
    for city in client.get("/api/cities").json():
        headers = eval_headers(client, city=city)
        listing = client.get("/api/restaurants", params={"limit": 20}, headers=headers).text
        assert "description" not in listing
    for record in records[:30]:
        menu = client.get(f"/api/restaurants/{record['id']}/menu", headers=headers).text
        assert "description" not in menu
        assert record["description"] not in menu


def test_spa_fallback_does_not_swallow_api_paths(client: TestClient) -> None:
    assert "eatzz spa" in client.get("/orders/123").text
    assert "eatzz spa" in client.get("/").text
    assert "eatzz spa" in client.get("/..%2f..%2ftest.db").text
    assert client.get("/api/unknown").status_code == 404


def test_malformed_requests_use_the_common_error_shape(client: TestClient) -> None:
    response = client.post("/api/eval/token", json={"diet": "keto", "city": "Pune"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "diet" in response.json()["error"]["message"]


def test_restaurants_can_be_filtered_by_name(client: TestClient) -> None:
    found = client.get(
        "/api/restaurants", params={"restaurant_name": "CHAAT HUB 1"}, headers=eval_headers(client)
    ).json()
    assert found["restaurants"]
    assert all("Chaat Hub 1" in view["name"] for view in found["restaurants"])
