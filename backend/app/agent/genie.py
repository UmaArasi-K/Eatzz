"""Runs one chat turn and yields the events of the chat contract."""

import asyncio
import logging
import time
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import openai
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.graph import DinerContext, build_genie_graph
from app.agent.replies import CONTENT_REFUSED_REPLY

logger = logging.getLogger(__name__)

ToolLoader = Callable[[str], Awaitable[list[BaseTool]]]
ChatEvent = tuple[str, dict[str, Any]]

RATE_LIMITED_MESSAGE = "Rate limit reached. Please try again in a moment."
FAILED_TURN_MESSAGE = "Genie could not complete that request. Please try again."


def is_content_filtered(failure: openai.BadRequestError) -> bool:
    return failure.code == "content_filter" or "content_filter" in str(failure)


async def forget_turn(graph: Any, config: dict[str, Any], human_message_id: str) -> None:
    """Removes a refused message, and what followed it, so it is not sent to the model again."""
    messages = (await graph.aget_state(config)).values.get("messages", [])
    start = next((i for i, message in enumerate(messages) if message.id == human_message_id), None)
    if start is not None:
        removals = [RemoveMessage(id=message.id) for message in messages[start:]]
        refusal = AIMessage(CONTENT_REFUSED_REPLY)
        await graph.aupdate_state(config, {"messages": [*removals, refusal]}, as_node="apologise")


class Genie:
    """Holds conversation memory, keyed by (user, thread)."""

    def __init__(self) -> None:
        self._checkpointer = InMemorySaver()
        self._conversation_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        # Conversations whose last message never reached the graph.
        self._confirmations_to_drop: set[str] = set()

    async def run_turn(
        self,
        *,
        diner: DinerContext,
        thread_id: str,
        message: str,
        bearer_token: str,
        model_factory: Callable[[], BaseChatModel],
        tool_loader: ToolLoader,
    ) -> AsyncIterator[ChatEvent]:
        started_at = time.perf_counter()
        conversation_key = f"{diner.user_id}:{thread_id}"
        totals = {"input_tokens": 0, "output_tokens": 0, "tool_call_count": 0}
        graph_started = False
        try:
            async with self._conversation_locks[conversation_key]:
                tools = await tool_loader(bearer_token)
                graph = build_genie_graph(model_factory(), tools, diner, self._checkpointer)
                config = {"configurable": {"thread_id": conversation_key}, "recursion_limit": 40}
                human_message = HumanMessage(message, id=uuid.uuid4().hex)
                new_input: dict[str, Any] = {"messages": [human_message]}
                if conversation_key in self._confirmations_to_drop:
                    new_input["pending_confirmation"] = None
                graph_started = True
                stream = graph.astream(new_input, config, stream_mode=["custom", "updates"])
                try:
                    async for mode, chunk in stream:
                        self._confirmations_to_drop.discard(conversation_key)
                        if mode == "custom":
                            yield chunk
                            continue
                        for update in chunk.values():
                            for counter in totals:
                                # Each node reports the running total of this turn.
                                totals[counter] = (update or {}).get(counter, totals[counter])
                except openai.BadRequestError as failure:
                    if not is_content_filtered(failure):
                        raise
                    await forget_turn(graph, config, str(human_message.id))
                    yield "token", {"text": CONTENT_REFUSED_REPLY}
        except openai.RateLimitError:
            yield "error", {"message": RATE_LIMITED_MESSAGE}
        except Exception as failure:
            # Only the type is logged: provider messages can contain configuration values.
            logger.error("Genie turn failed: %s", type(failure).__name__)
            yield "error", {"message": FAILED_TURN_MESSAGE}
        if not graph_started:
            self._confirmations_to_drop.add(conversation_key)
        latency_ms = int((time.perf_counter() - started_at) * 1000)
        yield "done", {**totals, "latency_ms": latency_ms}
