"""A scripted chat model and fake MCP tools, so agent tests never use the network."""

import json
from typing import Any

from langchain_core.messages import AIMessageChunk
from langchain_core.tools import StructuredTool, ToolException

from app.agent.genie import Genie
from app.agent.graph import DinerContext

DINER = DinerContext(
    user_id="1", city="Pune", diet="veg", allergens=("peanut",), default_budget_rupees=500
)


class ScriptedModel:
    """Replays one scripted reply per call and records what it was shown."""

    def __init__(self, *replies: AIMessageChunk) -> None:
        self.replies = list(replies)
        self.prompts: list[list[Any]] = []
        self.bound_tool_names: list[str] = []

    def bind_tools(self, tools):
        self.bound_tool_names = [tool.name for tool in tools]
        return self

    async def astream(self, prompt):
        self.prompts.append(list(prompt))
        yield self.replies.pop(0)


def says(text: str) -> AIMessageChunk:
    return AIMessageChunk(
        content=text, usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    )


def calls(name: str, **arguments: Any) -> AIMessageChunk:
    return AIMessageChunk(
        content="",
        tool_call_chunks=[{"name": name, "args": json.dumps(arguments), "id": f"c-{name}", "index": 0}],
    )


class FakeShop:
    """In-memory stand-in for the Eatzz MCP server."""

    def __init__(self, unit_price: int = 150) -> None:
        self.unit_price = unit_price
        self.quantity = 0
        self.placed: list[dict[str, Any]] = []
        self.restaurant_description = ""
        self.place_error = ""

    def cart(self) -> dict[str, Any]:
        total = self.unit_price * self.quantity
        items = [
            {
                "dish_id": "D0001",
                "name": "Paneer Biryani",
                "quantity": self.quantity,
                "unit_price_rupees": self.unit_price,
                "line_total_rupees": total,
            }
        ]
        return {
            "restaurant_id": "R001",
            "restaurant_name": "Spice House",
            "items": items if self.quantity else [],
            "total_rupees": total,
            "delivery_eta_minutes": 25,
            "budget_rupees": 500,
            "exceeds_budget": total > 500,
            "requires_high_value_confirmation": total > 2000,
        }

    def tools(self) -> list[StructuredTool]:
        async def add_to_cart(dish_id: str, quantity: int = 1, set_exact_quantity: bool = False) -> str:
            self.quantity = quantity if set_exact_quantity else self.quantity + quantity
            return json.dumps(self.cart())

        async def view_cart() -> str:
            return json.dumps(self.cart())

        async def search_restaurants(dish_query: str = "") -> str:
            restaurant = {"restaurant_id": "R001", "description": self.restaurant_description}
            return json.dumps({"restaurants": [restaurant]})

        async def preview_order() -> str:
            return json.dumps(
                {
                    "confirmation_id": f"conf-{self.quantity}",
                    "expires_at": "2099-01-01T00:00:00Z",
                    "cart": self.cart(),
                    "requires_high_value_confirmation": self.cart()["total_rupees"] > 2000,
                }
            )

        async def place_order(confirmation_id: str, confirm_high_value: bool = False) -> str:
            if self.place_error:
                raise ToolException(self.place_error)
            self.placed.append(
                {"confirmation_id": confirmation_id, "confirm_high_value": confirm_high_value}
            )
            return json.dumps(
                {
                    "order_id": "O1",
                    "status": "PLACED",
                    "restaurant_name": "Spice House",
                    "total_rupees": self.cart()["total_rupees"],
                    "delivery_eta_minutes": 25,
                }
            )

        tools = [
            StructuredTool.from_function(coroutine=function, name=function.__name__, description="fake")
            for function in (add_to_cart, view_cart, search_restaurants, preview_order, place_order)
        ]
        for tool in tools:
            tool.handle_tool_error = True
        return tools


async def chat_turn(
    genie: Genie,
    shop: FakeShop,
    model: ScriptedModel,
    message: str,
    *,
    thread_id: str = "t1",
    diner: DinerContext = DINER,
) -> list[tuple[str, dict[str, Any]]]:
    async def load_tools(_token: str):
        return shop.tools()

    return [
        event
        async for event in genie.run_turn(
            diner=diner,
            thread_id=thread_id,
            message=message,
            bearer_token="test-token",
            model_factory=lambda: model,
            tool_loader=load_tools,
        )
    ]


def names(events) -> list[str]:
    return [name for name, _ in events]


def reply_of(events) -> str:
    return "".join(payload["text"] for name, payload in events if name == "token")
