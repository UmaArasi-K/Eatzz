"""Genie chat endpoint: `POST /api/chat`, answered as a server-sent event stream."""

from collections.abc import AsyncIterator, Callable

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field

from app.agent.chat_model import azure_chat_model
from app.agent.genie import Genie, ToolLoader
from app.agent.graph import DinerContext
from app.agent.mcp_tools import load_user_tools
from app.interfaces.chat.sse import sse_frame
from app.interfaces.rest.dependencies import get_bearer_token, get_current_user

router = APIRouter(prefix="/api", tags=["chat"])
genie = Genie()


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=2000)


def get_chat_model_factory() -> Callable[[], BaseChatModel]:
    return azure_chat_model


def get_tool_loader() -> ToolLoader:
    return load_user_tools


@router.post("/chat")
async def chat(
    request: ChatRequest,
    user=Depends(get_current_user),
    bearer_token: str = Depends(get_bearer_token),
    model_factory: Callable[[], BaseChatModel] = Depends(get_chat_model_factory),
    tool_loader: ToolLoader = Depends(get_tool_loader),
) -> StreamingResponse:
    diner = DinerContext(
        user_id=str(user.user_id),
        city=user.city,
        diet=str(getattr(user.diet, "value", user.diet)),
        allergens=tuple(str(getattr(allergen, "value", allergen)) for allergen in user.allergens),
        default_budget_rupees=user.default_budget_rupees,
    )

    async def event_stream() -> AsyncIterator[str]:
        async for event_name, payload in genie.run_turn(
            diner=diner,
            thread_id=request.thread_id,
            message=request.message,
            bearer_token=bearer_token,
            model_factory=model_factory,
            tool_loader=tool_loader,
        ):
            yield sse_frame(event_name, payload)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
