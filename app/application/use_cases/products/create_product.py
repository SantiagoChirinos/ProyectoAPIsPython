from uuid import uuid4

from app.application.dtos.product_dtos import CreateProductInput, ProductOutput
from app.domain.entities.product import Product
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError
from app.domain.ports.repositories import ProductRepositoryProtocol
from app.domain.ports.security import ClockProtocol


class CreateProductUseCase:
    """Create a new product in the catalog (ADMIN only)."""

    def __init__(
        self,
        product_repository: ProductRepositoryProtocol,
        clock: ClockProtocol,
    ) -> None:
        self._product_repository = product_repository
        self._clock = clock

    def execute(self, data: CreateProductInput, *, actor_role: UserRole) -> ProductOutput:
        if actor_role != UserRole.ADMIN:
            raise ForbiddenRoleError("Only ADMIN users can create products.")

        product = Product(
            id=uuid4(),
            name=data.name,
            description=data.description,
            price=data.price,
            available_stock=data.available_stock,
            created_at=self._clock.now_utc(),
        )
        saved = self._product_repository.save(product)
        return ProductOutput(
            id=saved.id,
            name=saved.name,
            description=saved.description,
            price=saved.price,
            available_stock=saved.available_stock,
            created_at=saved.created_at,
        )
