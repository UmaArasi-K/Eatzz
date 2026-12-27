"""Replies written by code from tool output, so they cannot be invented by the model."""

from typing import Any

NOT_PLACED_REPLY = "Okay, I have not placed the order. Your cart is unchanged."
NOTHING_TO_SAY_REPLY = "Sorry, I could not finish that. Could you say it again in a different way?"
NOT_PREPARED_REPLY_PREFIX = "I could not prepare your order"
FALLBACK_REPLY_MARKERS = ("Sorry, I could not finish that", NOT_PREPARED_REPLY_PREFIX)
CONTENT_REFUSED_REPLY = "I cannot help with that request. I can help you find and order food."


def _item_lines(items: list[dict[str, Any]]) -> list[str]:
    return [
        f"- {item['quantity']} x {item['name']}: \u20b9{item['line_total_rupees']}"
        if "line_total_rupees" in item
        else f"- {item.get('quantity', 1)} x {item.get('name', 'item')}"
        for item in items
    ]


def cart_preview_reply(preview: dict[str, Any], awaiting_yes: bool = True) -> str:
    cart = preview["cart"]
    lines = [f"Here is your cart from {cart.get('restaurant_name')}:", *_item_lines(cart["items"])]
    lines.append(f"Total: \u20b9{cart['total_rupees']}")
    if cart.get("delivery_eta_minutes") is not None:
        lines.append(f"Estimated delivery: {cart['delivery_eta_minutes']} minutes")
    if cart.get("exceeds_budget"):
        lines.append(f"This is above your usual budget of \u20b9{cart.get('budget_rupees')}.")
    if preview.get("requires_high_value_confirmation"):
        lines.append("This is a high value order, so I will ask you to confirm twice.")
    if awaiting_yes:
        lines.append('Reply "yes" to place the order, or tell me what to change.')
    else:
        lines.append("Nothing is ordered yet. Please answer my question first.")
    return "\n".join(lines)


def high_value_reply(preview: dict[str, Any]) -> str:
    return (
        f"Please confirm once more: this order totals \u20b9{preview['cart']['total_rupees']}, "
        'which is above \u20b92000. Reply "yes" again to place it.'
    )


def order_placed_reply(order: dict[str, Any]) -> str:
    return (
        f"Order {order['order_id']} is placed with {order.get('restaurant_name')}. "
        f"Total: \u20b9{order.get('total_rupees')}. Status: {order.get('status')}. "
        f"Estimated delivery: {order.get('delivery_eta_minutes')} minutes."
    )


def order_failed_reply(error_text: str) -> str:
    return f"I could not place the order: {error_text[:300]}"
