"""Business rule violations, identified by the error codes shared with REST and MCP clients."""

from enum import StrEnum


class ErrorCode(StrEnum):
    ALLERGEN_BLOCKED = "ALLERGEN_BLOCKED"
    DIET_BLOCKED = "DIET_BLOCKED"
    RESTAURANT_CLOSED = "RESTAURANT_CLOSED"
    CART_RESTAURANT_CONFLICT = "CART_RESTAURANT_CONFLICT"
    EMPTY_CART = "EMPTY_CART"
    CONFIRMATION_INVALID = "CONFIRMATION_INVALID"
    HIGH_VALUE_CONFIRMATION_REQUIRED = "HIGH_VALUE_CONFIRMATION_REQUIRED"
    NOT_FOUND = "NOT_FOUND"
    ORDER_NOT_CANCELLABLE = "ORDER_NOT_CANCELLABLE"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    EMAIL_TAKEN = "EMAIL_TAKEN"
    INVALID_QUANTITY = "INVALID_QUANTITY"


class DomainError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(f"{code.value}: {message}")
        self.code = code
        self.message = message
