from uuid import UUID

from app.application.dtos.order_dtos import AddOrderItemInput, OrderOutput, order_to_output
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, OrderNotFoundError, ProductNotFoundError
from app.domain.ports.unit_of_work import UnitOfWorkProtocol


class AddOrderItemUseCase:
    """Add a product and quantity to a customer's PENDING order.

    The order is read with ``for_update=True`` inside a UnitOfWork so that adding
    items is serialized with ``ConfirmOrderUseCase``: an item can never slip into an
    order after its stock was validated and deducted.
    """

    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    def execute(
        self,
        data: AddOrderItemInput,
        *,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> OrderOutput:
        if actor_role != UserRole.CUSTOMER:
            raise ForbiddenRoleError("Only CUSTOMER users can modify orders.")

        with self._uow:
            order = self._uow.orders.get_by_id(data.order_id, for_update=True)
            if order is None:
                raise OrderNotFoundError(f"Order not found: {data.order_id}")
            order.ensure_owned_by(actor_id)

            product = self._uow.products.get_by_id(data.product_id)
            if product is None:
                raise ProductNotFoundError(f"Product not found: {data.product_id}")

            order.add_item(
                product_id=product.id,
                quantity=data.quantity,
                unit_price=product.price,
            )
            updated = self._uow.orders.update(order)
            self._uow.commit()
            return order_to_output(updated)
