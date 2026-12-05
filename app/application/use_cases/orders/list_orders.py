from uuid import UUID

from app.application.dtos.order_dtos import OrderOutput, order_to_output
from app.domain.enums import UserRole
from app.domain.ports.repositories import OrderRepositoryProtocol


class ListOrdersUseCase:
    """List orders (CUSTOMER: own only; ADMIN: all)."""

    def __init__(self, order_repository: OrderRepositoryProtocol) -> None:
        self._order_repository = order_repository

    def execute(self, *, actor_id: UUID, actor_role: UserRole) -> list[OrderOutput]:
        if actor_role == UserRole.ADMIN:
            orders = self._order_repository.list_all()
        else:
            orders = self._order_repository.list_by_customer(actor_id)
        return [order_to_output(order) for order in orders]
