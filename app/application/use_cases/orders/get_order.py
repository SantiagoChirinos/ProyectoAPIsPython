from uuid import UUID

from app.application.dtos.order_dtos import OrderOutput, order_to_output
from app.domain.enums import UserRole
from app.domain.exceptions import OrderNotFoundError
from app.domain.ports.repositories import OrderRepositoryProtocol


class GetOrderUseCase:
    """Retrieve an order by UUID (CUSTOMER: own only; ADMIN: any)."""

    def __init__(self, order_repository: OrderRepositoryProtocol) -> None:
        self._order_repository = order_repository

    def execute(
        self,
        *,
        order_id: UUID,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> OrderOutput:
        order = self._order_repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(f"Order not found: {order_id}")
        if actor_role == UserRole.CUSTOMER:
            order.ensure_owned_by(actor_id)
        return order_to_output(order)
