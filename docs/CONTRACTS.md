# Shared contracts (source of truth for all builders)

## Layout and ownership
```
backend/pyproject.toml, backend/app/config.py   main session (already written)
backend/app/{domain,application,infrastructure}  backend-builder
backend/app/interfaces/{rest,mcp}, app/main.py   backend-builder
backend/app/agent, backend/app/interfaces/chat   ai-builder
backend/tests/{domain,application,api,mcp}       backend-builder
backend/tests/agent, backend/evals               ai-builder
frontend/                                        ui-builder
Dockerfile, compose, CI, docs                    main session
```
Python 3.12, uv. Run from `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run mypy app`.
Imports are `app.…`. Sync SQLAlchemy 2. SQLite by default, Postgres via `DATABASE_URL`.

## Code rules
- Clean architecture: domain imports nothing outward; interfaces call application use cases only.
- Names say what the value holds. A function does only what its name says; split otherwise. No `utils.py`.
- Never commit secrets. Never print `.env` values.

## Domain
`UserProfile(user_id, name, city, address, latitude, longitude, diet, allergens: list[str], default_budget_rupees)`
in `app/domain/models.py`. `diet` is `veg | jain | eggetarian | nonveg`.
- veg: dish `veg_type == "veg"`; jain: `jain_friendly`; eggetarian: veg or egg; nonveg: any.
- Allergens: `dairy, egg, gluten, peanut, shellfish, soy, tree_nut`. Any overlap blocks the dish.
- Closed = `is_open: false` (opening hours are not enforced).
- ETA minutes = prep minutes (max over cart items) + haversine km × 3, rounded up.
- A user without coordinates uses the mean lat/lng of the restaurants in their city.
- Order status is computed from elapsed time, `order_stage_seconds` per step:
  PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. CANCELLED allowed only from PLACED or ACCEPTED.
- Cart holds one restaurant. High value = total > 2000.
- Confirmation: server side, single use, expires after `confirmation_ttl_seconds`, bound to user and a hash of cart contents.
- Restaurant `description` is never returned by REST or MCP. No MCP tool changes address or profile.

## Error codes
`ALLERGEN_BLOCKED, DIET_BLOCKED, RESTAURANT_CLOSED, CART_RESTAURANT_CONFLICT, EMPTY_CART,
CONFIRMATION_INVALID, HIGH_VALUE_CONFIRMATION_REQUIRED, NOT_FOUND, ORDER_NOT_CANCELLABLE,
INVALID_CREDENTIALS, EMAIL_TAKEN, INVALID_QUANTITY, VALIDATION_ERROR`
A restaurant outside the user's city is `NOT_FOUND` (it does not deliver there).
REST body: `{"error": {"code": "...", "message": "..."}}`. MCP: tool error whose text contains `CODE: message`.
Quantity limit 1..50.

## Shapes
```
DishView   {dish_id, name, restaurant_id, veg_type, jain_friendly, spice_level, allergens[], price_rupees,
            prep_minutes, rating, blocked_reason: str|null}
RestaurantView {restaurant_id, name, city, cuisine, rating, is_open, price_band, delivery_eta_minutes,
            matching_dishes: DishView[]}            # only dishes safe for this user, max 3
CartView   {restaurant_id|null, restaurant_name|null, items:[{dish_id,name,quantity,unit_price_rupees,line_total_rupees}],
            total_rupees, delivery_eta_minutes|null, budget_rupees, exceeds_budget, requires_high_value_confirmation}
PreviewView {confirmation_id, expires_at, cart: CartView, requires_high_value_confirmation}
OrderView  {order_id, status, restaurant_name, items, total_rupees, delivery_eta_minutes, placed_at}
```

## MCP tools (`/mcp`, Streamable HTTP, `Authorization: Bearer <token>`; 401 without it)
Stateless HTTP, JSON responses, typed input and output schemas. City comes from the user's profile.
- `search_restaurants(dish_query?, cuisine?, veg_only?, max_price_rupees?, min_rating?, max_eta_minutes?, min_spice_level?, restaurant_name?, limit=5)`
  → `{restaurants: RestaurantView[], blocked_match_count: int, blocked_reasons: str[]}`
  (`blocked_*` count dishes that matched the text/price filters but were unsafe for this user)
- `get_menu(restaurant_id)` → `{restaurant: RestaurantView, dishes: DishView[]}` (all dishes, unsafe ones marked)
- `add_to_cart(dish_id, quantity=1, set_exact_quantity=false, clear_cart_first=false)` → `CartView`
  (`set_exact_quantity=true, quantity=0` removes the dish)
- `view_cart()` → `CartView`
- `preview_order()` → `PreviewView`
- `place_order(confirmation_id, confirm_high_value=false)` → `OrderView`
- `track_order(order_id)` → `OrderView`
- `cancel_order(order_id)` → `OrderView`

## REST
- `POST /api/auth/register {email,password,name,city,address,diet,allergens,default_budget_rupees}` → `{token, profile}`
- `POST /api/auth/login {email,password}` → `{token, profile}`
- `GET|PUT /api/profile` → profile (PUT: name, city, address, diet, allergens, default_budget_rupees)
- `POST /api/eval/token {diet, allergens, city, budget}` → `{token}` (fresh user, no auth)
- `GET /api/restaurants` (same filters as search) → same shape as `search_restaurants`
- `GET /api/restaurants/{restaurant_id}/menu` → same shape as `get_menu`
- `GET /api/cart`, `POST /api/cart/items {dish_id, quantity, set_exact_quantity, clear_cart_first}`, `DELETE /api/cart` → `CartView`
- `POST /api/orders/preview`, `POST /api/orders {confirmation_id, confirm_high_value}`
- `GET /api/orders` → `OrderView[]`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel`
- `GET /api/cities` → `string[]` (no auth), `GET /health` → `{"status":"ok"}`
All except register, login, eval token, cities and health need the bearer token.

## Chat (ai-builder serves, ui-builder consumes)
`POST /api/chat {thread_id, message}` with bearer token → `text/event-stream`, frames `event: X\ndata: <json>\n\n`
- `token {text}` · `tool_call {call_id, name, arguments}` · `tool_result {call_id, name, is_error, summary}`
- `cart CartView` · `awaiting_confirmation PreviewView` · `order_placed OrderView` · `error {message}`
- `done {input_tokens, output_tokens, latency_ms, tool_call_count}` (always last)
Threads are scoped to the authenticated user.

## Cross-module imports
- ai-builder uses `from app.interfaces.rest.dependencies import get_current_user, get_bearer_token`
  (FastAPI dependencies returning `UserProfile` and `str`).
- `app.main` includes `app.interfaces.chat.router.router` (a stub exists; ai-builder replaces it).
- Genie calls the tools only through MCP at `settings.mcp_server_url` with the user's token.
- App factory: `app.main:create_app()`, module-level `app`.
