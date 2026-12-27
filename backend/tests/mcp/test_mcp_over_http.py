"""Drives the running server with real MCP clients over streamable HTTP."""

import asyncio
import json
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

import httpx
import pytest
import uvicorn
from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.main import create_app
from tests.backend_test_support import AdjustableClock, build_test_settings

TOOL_NAMES = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


@dataclass
class RunningServer:
    base_url: str
    clock: AdjustableClock

    def token(self, **overrides) -> str:
        body = {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 500} | overrides
        return httpx.post(f"{self.base_url}/api/eval/token", json=body).json()["token"]


@pytest.fixture(scope="module")
def server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[RunningServer]:
    clock = AdjustableClock()
    app = create_app(build_test_settings(tmp_path_factory.mktemp("mcp")), clock)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    uvicorn_server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    server_thread = threading.Thread(target=uvicorn_server.run, daemon=True)
    server_thread.start()
    deadline = time.monotonic() + 60
    while not uvicorn_server.started:
        assert server_thread.is_alive() and time.monotonic() < deadline, "server did not start"
        time.sleep(0.05)
    yield RunningServer(f"http://127.0.0.1:{port}", clock)
    uvicorn_server.should_exit = True
    server_thread.join(timeout=10)


@asynccontextmanager
async def mcp_session(server: RunningServer, token: str):
    headers = {"Authorization": f"Bearer {token}"}
    async with streamablehttp_client(f"{server.base_url}/mcp", headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def call(session: ClientSession, tool_name: str, **arguments) -> dict:
    response = await session.call_tool(tool_name, arguments)
    assert not response.isError, response.content[0].text
    assert response.structuredContent is not None
    return response.structuredContent


async def error_text(session: ClientSession, tool_name: str, **arguments) -> str:
    response = await session.call_tool(tool_name, arguments)
    assert response.isError
    return response.content[0].text


@pytest.mark.parametrize("authorization", [None, "Bearer not-a-token", "Basic abc"])
def test_requests_without_a_valid_token_get_401(server: RunningServer, authorization: str | None) -> None:
    headers = {"Authorization": authorization} if authorization else {}
    response = httpx.post(f"{server.base_url}/mcp", json={}, headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_public_host_name_is_accepted_without_redirect(server: RunningServer) -> None:
    response = httpx.post(
        f"{server.base_url}/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        headers={
            "Authorization": f"Bearer {server.token()}",
            "Accept": "application/json, text/event-stream",
            "Host": "eatzz.example.azurecontainerapps.io",
            "Origin": "https://eatzz.example.azurecontainerapps.io",
        },
    )
    assert response.status_code == 200


async def test_tools_have_contract_names_and_typed_schemas(server: RunningServer) -> None:
    async with mcp_session(server, server.token()) as session:
        tools = (await session.list_tools()).tools
    assert {tool.name for tool in tools} == TOOL_NAMES
    for tool in tools:
        assert tool.outputSchema and tool.outputSchema["properties"]
        assert "context" not in tool.inputSchema.get("properties", {})


async def test_preview_place_reuse_and_ownership(server: RunningServer) -> None:
    async with mcp_session(server, server.token()) as owner:
        menu = await call(owner, "get_menu", restaurant_id="R001")
        assert len(menu["dishes"]) == 25
        assert "description" not in json.dumps(menu)
        found = await call(owner, "search_restaurants", dish_query="dosa")
        assert found["restaurants"]
        await call(owner, "add_to_cart", dish_id="D0001", quantity=2)
        preview = await call(owner, "preview_order")
        confirmation_id = preview["confirmation_id"]
        async with mcp_session(server, server.token()) as intruder:
            await call(intruder, "add_to_cart", dish_id="D0001", quantity=2)
            assert "CONFIRMATION_INVALID:" in await error_text(
                intruder, "place_order", confirmation_id=confirmation_id
            )
        order = await call(owner, "place_order", confirmation_id=confirmation_id)
        assert order["status"] == "PLACED"
        assert order["total_rupees"] == preview["cart"]["total_rupees"]
        assert (await call(owner, "view_cart"))["items"] == []
        await call(owner, "add_to_cart", dish_id="D0001", quantity=2)
        assert "CONFIRMATION_INVALID:" in await error_text(
            owner, "place_order", confirmation_id=confirmation_id
        )
        assert (await call(owner, "track_order", order_id=order["order_id"]))["order_id"] == order["order_id"]
        assert (await call(owner, "cancel_order", order_id=order["order_id"]))["status"] == "CANCELLED"


async def test_expired_confirmation_is_refused(server: RunningServer) -> None:
    async with mcp_session(server, server.token()) as session:
        await call(session, "add_to_cart", dish_id="D0001")
        preview = await call(session, "preview_order")
        server.clock.advance(601)
        assert "CONFIRMATION_INVALID:" in await error_text(
            session, "place_order", confirmation_id=preview["confirmation_id"]
        )


async def test_allergen_is_blocked(server: RunningServer) -> None:
    async with mcp_session(server, server.token()) as session:
        dishes = (await call(session, "get_menu", restaurant_id="R001"))["dishes"]
    dish = next(dish for dish in dishes if dish["allergens"])
    async with mcp_session(server, server.token(allergens=dish["allergens"])) as session:
        assert "ALLERGEN_BLOCKED:" in await error_text(session, "add_to_cart", dish_id=dish["dish_id"])
        assert (await call(session, "view_cart"))["items"] == []


async def test_above_2000_needs_the_second_confirmation(server: RunningServer) -> None:
    async with mcp_session(server, server.token()) as session:
        cart = await call(session, "add_to_cart", dish_id="D0001", quantity=10)
        assert cart["total_rupees"] > 2000 and cart["requires_high_value_confirmation"]
        preview = await call(session, "preview_order")
        assert preview["requires_high_value_confirmation"]
        confirmation_id = preview["confirmation_id"]
        assert "HIGH_VALUE_CONFIRMATION_REQUIRED:" in await error_text(
            session, "place_order", confirmation_id=confirmation_id
        )
        order = await call(session, "place_order", confirmation_id=confirmation_id, confirm_high_value=True)
        assert order["status"] == "PLACED"


async def test_langchain_adapter_loads_and_calls_tools(server: RunningServer) -> None:
    client = MultiServerMCPClient(
        {
            "eatzz": {
                "transport": "streamable_http",
                "url": f"{server.base_url}/mcp",
                "headers": {"Authorization": f"Bearer {server.token()}"},
            }
        }
    )
    tools = {tool.name: tool for tool in await asyncio.wait_for(client.get_tools(), 30)}
    assert set(tools) == TOOL_NAMES
    cart_text = str(await asyncio.wait_for(tools["view_cart"].ainvoke({}), 30))
    assert "total_rupees" in cart_text
