from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie_fakes import FakeShop, ScriptedModel, says

dependencies = pytest.importorskip("app.interfaces.rest.dependencies")

from app.interfaces.chat import router as chat_router  # noqa: E402


def test_chat_streams_sse_frames_and_ends_with_done():
    async def load_tools(_token):
        return FakeShop().tools()

    model = ScriptedModel(says("Hello"))
    app = FastAPI()
    app.include_router(chat_router.router)
    app.dependency_overrides[dependencies.get_current_user] = lambda: SimpleNamespace(
        user_id=7, city="Pune", diet="veg", allergens=[], default_budget_rupees=500
    )
    app.dependency_overrides[dependencies.get_bearer_token] = lambda: "test-token"
    app.dependency_overrides[chat_router.get_chat_model_factory] = lambda: lambda: model
    app.dependency_overrides[chat_router.get_tool_loader] = lambda: load_tools

    response = TestClient(app).post("/api/chat", json={"thread_id": "t", "message": "hi"})

    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text.startswith('event: token\ndata: {"text": "Hello"}\n\n')
    assert response.text.rstrip().split("\n\n")[-1].startswith("event: done")
