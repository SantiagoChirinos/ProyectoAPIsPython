from uuid import UUID

from app.application.dtos.product_dtos import ProductOutput
from app.domain.exceptions import ProductNotFoundError
from app.domain.ports.repositories import ProductRepositoryProtocol


class GetProductUseCase:
    """Retrieve a product by its UUID."""

    def __init__(self, product_repository: ProductRepositoryProtocol) -> None:
        self._product_repository = product_repository

    def execute(self, product_id: UUID) -> ProductOutput:
        product = self._product_repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product not found: {product_id}")
        return ProductOutput(
            id=product.id,
            name=product.name,
            description=product.description,
            price=product.price,
            available_stock=product.available_stock,
            created_at=product.created_at,
        )
