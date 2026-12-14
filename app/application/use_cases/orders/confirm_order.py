from uuid import UUID

from app.application.dtos.order_dtos import OrderOutput, order_to_output
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, OrderNotFoundError, ProductNotFoundError
from app.domain.ports.unit_of_work import UnitOfWorkProtocol


class ConfirmOrderUseCase:
    """Atomically validate stock, deduct inventory, and confirm a customer order."""

    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    def execute(
        self,
        *,
        order_id: UUID,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> OrderOutput:
        if actor_role != UserRole.CUSTOMER:
            raise ForbiddenRoleError("Only CUSTOMER users can confirm orders.")

        with self._uow:
            order = self._uow.orders.get_by_id(order_id, for_update=True)
            if order is None:
                raise OrderNotFoundError(f"Order not found: {order_id}")

            order.ensure_owned_by(actor_id)
            # Las reglas RN-02/RN-05 viven en el dominio; se verifican aquí, antes de
            # bloquear filas de productos, para no tomar bloqueos que no se usarán.
            order.ensure_can_be_confirmed()

            # Lock products in deterministic UUID order to prevent deadlocks
            items_sorted = sorted(order.items, key=lambda item: item.product_id)
            locked_products = []
            for item in items_sorted:
                product = self._uow.products.get_by_id(item.product_id, for_update=True)
                if product is None:
                    raise ProductNotFoundError(f"Product not found: {item.product_id}")
                locked_products.append((product, item.quantity))

            for product, quantity in locked_products:
                product.decrease_stock(quantity)
                self._uow.products.update(product)

            order.confirm()
            updated_order = self._uow.orders.update(order)
            self._uow.commit()
            return order_to_output(updated_order)
