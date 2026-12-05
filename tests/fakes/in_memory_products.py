from dataclasses import replace
from uuid import UUID

from app.domain.entities.product import Product
from app.domain.exceptions import ProductNotFoundError


class InMemoryProductRepository:
    """In-memory fake implementing ProductRepositoryProtocol."""

    def __init__(self) -> None:
        self._products: dict[UUID, Product] = {}

    def get_by_id(self, product_id: UUID, *, for_update: bool = False) -> Product | None:
        _ = for_update
        product = self._products.get(product_id)
        return replace(product) if product is not None else None

    def list_all(self) -> list[Product]:
        return [replace(product) for product in self._products.values()]

    def save(self, product: Product) -> Product:
        stored = replace(product)
        self._products[stored.id] = stored
        return replace(stored)

    def update(self, product: Product) -> Product:
        if product.id not in self._products:
            raise ProductNotFoundError(f"Product not found: {product.id}")
        stored = replace(product)
        self._products[stored.id] = stored
        return replace(stored)
