from app.application.dtos.product_dtos import ProductStockOutput, UpdateProductStockInput
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, ProductNotFoundError
from app.domain.ports.repositories import ProductRepositoryProtocol


class UpdateProductStockUseCase:
    """Update available stock for a product (ADMIN only)."""

    def __init__(self, product_repository: ProductRepositoryProtocol) -> None:
        self._product_repository = product_repository

    def execute(
        self, data: UpdateProductStockInput, *, actor_role: UserRole
    ) -> ProductStockOutput:
        if actor_role != UserRole.ADMIN:
            raise ForbiddenRoleError("Only ADMIN users can update product stock.")
        product = self._product_repository.get_by_id(data.product_id)
        if product is None:
            raise ProductNotFoundError(f"Product not found: {data.product_id}")

        product.update_stock(data.available_stock)
        updated = self._product_repository.update(product)
        return ProductStockOutput(
            product_id=updated.id,
            name=updated.name,
            available_stock=updated.available_stock,
            in_stock=updated.available_stock > 0,
        )
