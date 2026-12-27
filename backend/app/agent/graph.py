"""LangGraph flow of one Genie turn.

receive_message -> place_confirmed_order   (pending preview and the message is a plain yes)
                -> decline_order           (pending preview and the message is a plain no)
                -> call_model <-> run_model_tools -> preview_cart -> present_preview

Only `place_confirmed_order` calls `place_order`; the model is never given that tool.
Any new message consumes the pending confirmation.
"""

import json
import re
import uuid
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agent import replies
from app.agent.confirmation_reply import is_affirmative, is_negative
from app.agent.grounding import (
    grounding_warning,
    numbers_stated_by_user,
    rupee_amounts_in_payload,
    ungrounded_amounts,
)
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.search_arguments import repair_search_arguments
from app.agent.tool_payloads import error_code_in, message_text, payload_of, summarise_tool_payload

MODEL_TOOL_NAMES = frozenset(
    {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "track_order",
        "cancel_order",
    }
)
CART_TOOL_NAMES = frozenset({"add_to_cart", "view_cart"})
MAX_MODEL_STEPS = 8
HISTORY_USER_TURNS = 8
HIGH_VALUE_THRESHOLD_RUPEES = 2000


@dataclass(frozen=True)
class DinerContext:
    """The parts of the user profile Genie needs. No name or address is sent to the model."""

    user_id: str
    city: str
    diet: str
    allergens: tuple[str, ...]
    default_budget_rupees: int


class GenieState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    pending_confirmation: dict[str, Any] | None
    approved_confirmation: dict[str, Any] | None
    declined_order: bool
    turn_preview: dict[str, Any] | None
    latest_cart: dict[str, Any] | None
    cart_changed: bool
    model_asked_question: bool
    model_steps: int
    known_amounts: list[float]
    input_tokens: int
    output_tokens: int
    tool_call_count: int


def emit_event(event_name: str, payload: dict[str, Any]) -> None:
    get_stream_writer()((event_name, payload))


def asks_blocking_question(reply_text: str) -> bool:
    """True when a "yes" could answer the model's own question rather than confirm the order."""
    questions = [sentence.lower() for sentence in re.findall(r"[^.!?\n]*\?", reply_text)]
    return any(
        re.search(r"\b(instead|which)\b", question)
        or not re.search(r"\b(order|preview|proceed|go ahead|confirm)\b", question)
        for question in questions
    )


def recent_history(messages: list[AnyMessage]) -> list[AnyMessage]:
    """The last few user turns, without tool calls that never got a result."""
    user_turn_starts = [index for index, message in enumerate(messages) if isinstance(message, HumanMessage)]
    if len(user_turn_starts) > HISTORY_USER_TURNS:
        messages = messages[user_turn_starts[-HISTORY_USER_TURNS] :]
    answered_ids = {message.tool_call_id for message in messages if isinstance(message, ToolMessage)}
    unanswered_ids: set[str] = set()
    history: list[AnyMessage] = []
    for message in messages:
        if isinstance(message, AIMessage) and message.tool_calls:
            call_ids = {str(call["id"]) for call in message.tool_calls}
            if not call_ids <= answered_ids:
                unanswered_ids |= call_ids
                continue
        if isinstance(message, ToolMessage) and message.tool_call_id in unanswered_ids:
            continue
        history.append(message)
    return history


def build_genie_graph(
    model: BaseChatModel,
    tools: list[BaseTool],
    diner: DinerContext,
    checkpointer: BaseCheckpointSaver,
):
    tools_by_name = {tool.name: tool for tool in tools}
    model_with_tools = model.bind_tools([tool for tool in tools if tool.name in MODEL_TOOL_NAMES])
    system_message = SystemMessage(
        SYSTEM_PROMPT.format(
            city=diner.city,
            diet=diner.diet,
            allergens=", ".join(diner.allergens) or "none",
            budget=diner.default_budget_rupees,
        )
    )

    async def call_tool(name: str, arguments: dict[str, Any], call_id: str) -> tuple[Any, bool]:
        """Calls one MCP tool and reports it to the tool trace."""
        emit_event("tool_call", {"call_id": call_id, "name": name, "arguments": arguments})
        try:
            tool_message = await tools_by_name[name].ainvoke(
                {"type": "tool_call", "id": call_id, "name": name, "args": arguments}
            )
            payload = payload_of(tool_message)
            is_error = tool_message.status == "error"
        except Exception as failure:  # a failed tool must not end the chat
            payload, is_error = {"message": f"Tool failed: {str(failure)[:300]}"}, True
        emit_event(
            "tool_result",
            {
                "call_id": call_id,
                "name": name,
                "is_error": is_error,
                "summary": summarise_tool_payload(payload, is_error),
            },
        )
        return payload, is_error

    def say(reply_text: str) -> AIMessage:
        emit_event("token", {"text": reply_text})
        return AIMessage(reply_text)

    def receive_message(state: GenieState) -> GenieState:
        message = message_text(state["messages"][-1].content)
        pending = state.get("pending_confirmation")
        known_amounts = set(state.get("known_amounts", []))
        known_amounts |= numbers_stated_by_user(message)
        known_amounts |= {float(diner.default_budget_rupees), float(HIGH_VALUE_THRESHOLD_RUPEES)}
        return {
            "pending_confirmation": None,
            "approved_confirmation": pending if pending and is_affirmative(message) else None,
            "declined_order": bool(pending) and is_negative(message),
            "turn_preview": None,
            "latest_cart": None,
            "cart_changed": False,
            "model_asked_question": False,
            "model_steps": 0,
            "known_amounts": sorted(known_amounts),
            "input_tokens": 0,
            "output_tokens": 0,
            "tool_call_count": 0,
        }

    def route_message(state: GenieState) -> str:
        if state.get("approved_confirmation"):
            return "place_confirmed_order"
        if state.get("declined_order"):
            return "decline_order"
        return "call_model"

    def decline_order(state: GenieState) -> GenieState:
        return {"messages": [say(replies.NOT_PLACED_REPLY)]}

    async def place_confirmed_order(state: GenieState) -> GenieState:
        approved = cast(dict[str, Any], state["approved_confirmation"])
        preview = approved["preview"]
        needs_second_yes = preview.get("requires_high_value_confirmation", False)
        if needs_second_yes and not approved.get("asked_twice"):
            reply = say(replies.high_value_reply(preview))
            emit_event("awaiting_confirmation", preview)
            return {
                "messages": [reply],
                "pending_confirmation": {"preview": preview, "asked_twice": True},
            }
        arguments: dict[str, Any] = {"confirmation_id": preview["confirmation_id"]}
        if needs_second_yes:
            arguments["confirm_high_value"] = True
        order, is_error = await call_tool("place_order", arguments, f"order-{uuid.uuid4().hex}")
        update: GenieState = {"tool_call_count": state["tool_call_count"] + 1}
        if not is_error:
            emit_event("order_placed", order)
            update["messages"] = [say(replies.order_placed_reply(order))]
            return update
        error_text = str(order.get("message", ""))
        update["messages"] = [say(replies.order_failed_reply(error_text) + "\n")]
        # The cart or the confirmation is stale: show a fresh preview and ask again.
        update["cart_changed"] = error_code_in(error_text) == "CONFIRMATION_INVALID"
        return update

    def route_after_order(state: GenieState) -> str:
        return "preview_cart" if state.get("cart_changed") else END

    async def call_model(state: GenieState) -> GenieState:
        response: Any = None
        prompt = [system_message, *recent_history(state["messages"])]
        async for chunk in model_with_tools.astream(prompt):
            text = message_text(chunk.content)
            if text:
                emit_event("token", {"text": text})
            response = chunk if response is None else response + chunk
        if response is None:
            return {"model_steps": state["model_steps"] + 1}
        reply_text = message_text(response.content)
        unverified = ungrounded_amounts(reply_text, state["known_amounts"])
        if unverified:
            warning = grounding_warning(unverified)
            emit_event("token", {"text": warning})
            reply_text += warning
        within_step_limit = state["model_steps"] + 1 < MAX_MODEL_STEPS
        tool_calls = getattr(response, "tool_calls", []) if within_step_limit else []
        usage: dict[str, Any] = dict(getattr(response, "usage_metadata", None) or {})
        return {
            "messages": [AIMessage(content=reply_text, tool_calls=tool_calls, id=response.id)],
            "model_asked_question": state.get("model_asked_question", False)
            or asks_blocking_question(reply_text),
            "model_steps": state["model_steps"] + 1,
            "input_tokens": state["input_tokens"] + usage.get("input_tokens", 0),
            "output_tokens": state["output_tokens"] + usage.get("output_tokens", 0),
        }

    def route_after_model(state: GenieState) -> str:
        last_message = state["messages"][-1]
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "run_model_tools"
        cart = state.get("latest_cart") or {}
        if state.get("turn_preview"):
            return "present_preview"
        if state.get("cart_changed") and cart.get("items"):
            return "preview_cart"
        if isinstance(last_message, AIMessage) and message_text(last_message.content):
            return END
        return "apologise"

    async def run_model_tools(state: GenieState) -> GenieState:
        user_messages = [
            message_text(message.content)
            for message in state["messages"]
            if isinstance(message, HumanMessage)
        ]
        # This turn or the one before it, so "yes, that one" can follow "cancel my order".
        asked_to_cancel = any("cancel" in message.lower() for message in user_messages[-2:])
        turn_preview = state.get("turn_preview")
        latest_cart = state.get("latest_cart")
        cart_changed = state.get("cart_changed", False)
        known_amounts = set(state["known_amounts"])
        tool_messages: list[AnyMessage] = []
        tool_calls = cast(AIMessage, state["messages"][-1]).tool_calls
        for call in tool_calls:
            name, arguments, call_id = call["name"], call["args"], str(call["id"])
            if name == "search_restaurants":
                user_words = " ".join(user_messages[-HISTORY_USER_TURNS:])
                arguments = repair_search_arguments(arguments, user_words)
            payload: Any
            if name not in MODEL_TOOL_NAMES or name not in tools_by_name:
                payload, is_error = {"message": f"The tool {name} is not available to you."}, True
            elif name == "cancel_order" and not asked_to_cancel:
                payload, is_error = {"message": "The user did not ask to cancel an order."}, True
            else:
                payload, is_error = await call_tool(name, arguments, call_id)
            known_amounts |= rupee_amounts_in_payload(payload)
            if not is_error and name in CART_TOOL_NAMES:
                emit_event("cart", payload)
                latest_cart = payload
                if name == "add_to_cart":
                    cart_changed, turn_preview = True, None
            if not is_error and name == "preview_order":
                turn_preview, latest_cart = payload, payload["cart"]
            tool_messages.append(
                ToolMessage(
                    content=json.dumps(payload, ensure_ascii=False),
                    tool_call_id=call_id,
                    name=name,
                    status="error" if is_error else "success",
                )
            )
        return {
            "messages": tool_messages,
            "turn_preview": turn_preview,
            "latest_cart": latest_cart,
            "cart_changed": cart_changed,
            "known_amounts": sorted(known_amounts),
            "tool_call_count": state["tool_call_count"] + len(tool_calls),
        }

    async def preview_cart(state: GenieState) -> GenieState:
        preview, is_error = await call_tool("preview_order", {}, f"preview-{uuid.uuid4().hex}")
        update: GenieState = {"tool_call_count": state["tool_call_count"] + 1, "cart_changed": False}
        if is_error:
            update["messages"] = [say(f"\n{replies.NOT_PREPARED_REPLY_PREFIX}: {preview.get('message', '')}")]
        else:
            update["turn_preview"] = preview
            update["known_amounts"] = sorted(
                set(state["known_amounts"]) | rupee_amounts_in_payload(preview)
            )
        return update

    def route_after_preview(state: GenieState) -> str:
        return "present_preview" if state.get("turn_preview") else END

    def present_preview(state: GenieState) -> GenieState:
        preview = cast(dict[str, Any], state["turn_preview"])
        emit_event("cart", preview["cart"])
        if state.get("model_asked_question"):
            # A "yes" would answer the question, so it must not also place the order.
            return {"messages": [say("\n\n" + replies.cart_preview_reply(preview, awaiting_yes=False))]}
        reply = say("\n\n" + replies.cart_preview_reply(preview))
        emit_event("awaiting_confirmation", preview)
        return {"messages": [reply], "pending_confirmation": {"preview": preview, "asked_twice": False}}

    def apologise(state: GenieState) -> GenieState:
        return {"messages": [say(replies.NOTHING_TO_SAY_REPLY)]}

    graph = StateGraph(GenieState)
    for node in (
        receive_message,
        decline_order,
        place_confirmed_order,
        call_model,
        run_model_tools,
        preview_cart,
        present_preview,
        apologise,
    ):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "receive_message")
    graph.add_conditional_edges(
        "receive_message", route_message, ["place_confirmed_order", "decline_order", "call_model"]
    )
    graph.add_conditional_edges("place_confirmed_order", route_after_order, ["preview_cart", END])
    graph.add_conditional_edges(
        "call_model",
        route_after_model,
        ["run_model_tools", "present_preview", "preview_cart", "apologise", END],
    )
    graph.add_edge("run_model_tools", "call_model")
    graph.add_conditional_edges("preview_cart", route_after_preview, ["present_preview", END])
    graph.add_edge("decline_order", END)
    graph.add_edge("present_preview", END)
    graph.add_edge("apologise", END)
    return graph.compile(checkpointer=checkpointer)
