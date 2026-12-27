from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.server import StreamableHTTPASGIApp
from starlette.routing import Route

from app.application.services import AppServices
from app.interfaces.mcp.bearer_gate import BearerGate

MCP_PATH = "/mcp"


def build_mcp_route(server: FastMCP, services: AppServices) -> Route:
    """A plain route (not a mount), so `/mcp` answers without a trailing-slash redirect."""
    server.streamable_http_app()  # creates the session manager that the lifespan must run
    protocol_app = StreamableHTTPASGIApp(server.session_manager)
    return Route(MCP_PATH, endpoint=BearerGate(protocol_app, services))
