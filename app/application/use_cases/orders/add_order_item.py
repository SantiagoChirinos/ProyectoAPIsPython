from uuid import UUID

from app.application.dtos.order_dtos import AddOrderItemInput, OrderOutput, order_to_output
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, OrderNotFoundError, ProductNotFoundError
from app.domain.ports.repositories import OrderRepositoryProtocol, ProductRepositoryProtocol


class AddOrderItemUseCase:
    """Add a product and quantity to a customer's PENDING order."""

    def __init__(
        self,
        order_repository: OrderRepositoryProtocol,
        product_repository: ProductRepositoryProtocol,
    ) -> None:
        self._order_repository = order_repository
        self._product_repository = product_repository

    def execute(
        self,
        data: AddOrderItemInput,
        *,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> OrderOutput:
        if actor_role != UserRole.CUSTOMER:
            raise ForbiddenRoleError("Only CUSTOMER users can modify orders.")

        order = self._order_repository.get_by_id(data.order_id)
        if order is None:
            raise OrderNotFoundError(f"Order not found: {data.order_id}")
        order.ensure_owned_by(actor_id)

        product = self._product_repository.get_by_id(data.product_id)
        if product is None:
            raise ProductNotFoundError(f"Product not found: {data.product_id}")

        order.add_item(
            product_id=product.id,
            quantity=data.quantity,
            unit_price=product.price,
        )
        updated = self._order_repository.update(order)
        return order_to_output(updated)
