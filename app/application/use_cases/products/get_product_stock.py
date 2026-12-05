from uuid import UUID

from app.application.dtos.product_dtos import ProductStockOutput
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, ProductNotFoundError
from app.domain.ports.repositories import ProductRepositoryProtocol


class GetProductStockUseCase:
    """Retrieve stock availability for a product (ADMIN only)."""

    def __init__(self, product_repository: ProductRepositoryProtocol) -> None:
        self._product_repository = product_repository

    def execute(self, product_id: UUID, *, actor_role: UserRole) -> ProductStockOutput:
        if actor_role != UserRole.ADMIN:
            raise ForbiddenRoleError("Only ADMIN users can inspect product stock.")
        product = self._product_repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product not found: {product_id}")
        return ProductStockOutput(
            product_id=product.id,
            name=product.name,
            available_stock=product.available_stock,
            in_stock=product.available_stock > 0,
        )
