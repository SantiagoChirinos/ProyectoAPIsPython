class DomainError(Exception):
    """Base class for pure domain exceptions."""


class InvalidUserDataError(DomainError):
    """Raised when user data violates domain invariants."""


class DuplicateEmailError(DomainError):
    """Raised when attempting to register an already used email."""


class InvalidCredentialsError(DomainError):
    """Raised when authentication credentials are invalid."""


class InvalidTokenError(DomainError):
    """Raised when an access token is missing, malformed, or expired."""


class ForbiddenRoleError(DomainError):
    """Raised when an authenticated user lacks required role permissions."""


class InvalidProductDataError(DomainError):
    """Raised when product data violates domain invariants."""


class ProductNotFoundError(DomainError):
    """Raised when a requested product does not exist."""


class InvalidQuantityError(DomainError):
    """Raised when an item or stock quantity is invalid (<= 0)."""


class InsufficientStockError(DomainError):
    """Raised when a product lacks sufficient available stock."""


class OrderNotFoundError(DomainError):
    """Raised when a requested order does not exist."""


class EmptyOrderError(DomainError):
    """Raised when attempting to confirm an order with no items (RN-02)."""


class OrderAlreadyConfirmedError(DomainError):
    """Raised when attempting to modify or re-confirm a confirmed order (RN-05)."""


class OrderOwnershipError(DomainError):
    """Raised when a customer attempts to access or modify another customer's order (RN-07)."""


class ConcurrentModificationError(DomainError):
    """Raised when an order was changed by another request at the same time (H-09)."""
