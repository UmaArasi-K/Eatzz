"""Reads MCP tool results as plain data."""

import json
import re
from typing import Any

from langchain_core.messages import ToolMessage

ERROR_CODES = (
    "ALLERGEN_BLOCKED",
    "DIET_BLOCKED",
    "RESTAURANT_CLOSED",
    "CART_RESTAURANT_CONFLICT",
    "EMPTY_CART",
    "CONFIRMATION_INVALID",
    "HIGH_VALUE_CONFIRMATION_REQUIRED",
    "NOT_FOUND",
    "ORDER_NOT_CANCELLABLE",
    "INVALID_QUANTITY",
)

UNTRUSTED_FIELDS = frozenset({"description"})


def message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        block if isinstance(block, str) else str(block.get("text", ""))
        for block in content
        if isinstance(block, str | dict)
    )


def without_untrusted_fields(payload: Any) -> Any:
    """Drops free-text fields written by restaurants, so no model ever reads them."""
    if isinstance(payload, dict):
        return {
            key: without_untrusted_fields(value)
            for key, value in payload.items()
            if key not in UNTRUSTED_FIELDS
        }
    if isinstance(payload, list):
        return [without_untrusted_fields(element) for element in payload]
    return payload


def payload_of(tool_message: ToolMessage) -> Any:
    artifact = tool_message.artifact
    if isinstance(artifact, dict) and artifact.get("structured_content") is not None:
        return without_untrusted_fields(artifact["structured_content"])
    text = message_text(tool_message.content)
    try:
        return without_untrusted_fields(json.loads(text))
    except json.JSONDecodeError:
        return {"message": text[:500]}


def error_code_in(error_text: str) -> str | None:
    found = re.search("|".join(ERROR_CODES), error_text)
    return found.group(0) if found else None


def summarise_tool_payload(payload: Any, is_error: bool) -> str:
    """One short line for the tool trace in the UI."""
    if not isinstance(payload, dict):
        return "done"
    if is_error:
        return str(payload.get("message", "failed"))[:200]
    if "restaurants" in payload:
        return f"{len(payload['restaurants'])} restaurants found"
    if "dishes" in payload:
        return f"{len(payload['dishes'])} dishes on the menu"
    if "confirmation_id" in payload:
        return f"preview ready, total \u20b9{payload.get('cart', {}).get('total_rupees', 0)}"
    if "order_id" in payload:
        return f"order {payload['order_id']}: {payload.get('status', '')}"
    if "items" in payload:
        return f"{len(payload['items'])} cart lines, total \u20b9{payload.get('total_rupees', 0)}"
    return "done"
