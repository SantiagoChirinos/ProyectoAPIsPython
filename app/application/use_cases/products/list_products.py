from app.application.dtos.product_dtos import ProductOutput
from app.domain.ports.repositories import ProductRepositoryProtocol


class ListProductsUseCase:
    """List all products in the catalog."""

    def __init__(self, product_repository: ProductRepositoryProtocol) -> None:
        self._product_repository = product_repository

    def execute(self) -> list[ProductOutput]:
        products = self._product_repository.list_all()
        return [
            ProductOutput(
                id=p.id,
                name=p.name,
                description=p.description,
                price=p.price,
                available_stock=p.available_stock,
                created_at=p.created_at,
            )
            for p in products
        ]
