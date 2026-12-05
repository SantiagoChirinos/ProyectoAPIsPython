from enum import StrEnum


class UserRole(StrEnum):
    """Supported user roles in the system."""

    ADMIN = "ADMIN"
    CUSTOMER = "CUSTOMER"


class OrderStatus(StrEnum):
    """Lifecycle states of a customer order."""

    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
