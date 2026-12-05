from uuid import UUID, uuid4

from app.application.dtos.order_dtos import OrderOutput, order_to_output
from app.domain.entities.order import Order
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError
from app.domain.ports.repositories import OrderRepositoryProtocol
from app.domain.ports.security import ClockProtocol


class CreateOrderUseCase:
    """Create a new empty PENDING order for a CUSTOMER."""

    def __init__(
        self,
        order_repository: OrderRepositoryProtocol,
        clock: ClockProtocol,
    ) -> None:
        self._order_repository = order_repository
        self._clock = clock

    def execute(self, *, customer_id: UUID, actor_role: UserRole) -> OrderOutput:
        if actor_role != UserRole.CUSTOMER:
            raise ForbiddenRoleError("Only CUSTOMER users can create orders.")

        order = Order(
            id=uuid4(),
            customer_id=customer_id,
            created_at=self._clock.now_utc(),
        )
        saved = self._order_repository.save(order)
        return order_to_output(saved)
