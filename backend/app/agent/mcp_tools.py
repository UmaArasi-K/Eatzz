"""Loads the Eatzz MCP tools over Streamable HTTP on behalf of one user."""

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config import get_settings


async def load_user_tools(bearer_token: str) -> list[BaseTool]:
    client = MultiServerMCPClient(
        {
            "eatzz": {
                "transport": "streamable_http",
                "url": get_settings().mcp_server_url,
                "headers": {"Authorization": f"Bearer {bearer_token}"},
            }
        }
    )
    return await client.get_tools()
