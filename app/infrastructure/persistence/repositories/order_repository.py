from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.domain.entities.order import Order
from app.domain.exceptions import ConcurrentModificationError, OrderNotFoundError
from app.infrastructure.persistence.mappers import (
    order_domain_to_model,
    order_item_domain_to_model,
    order_model_to_domain,
)
from app.infrastructure.persistence.models import OrderModel

# Unique (order_id, product_id): two requests inserted the same product at once.
_DUPLICATE_ITEM_CONSTRAINT = "uq_order_items_order_product"


class SqlModelOrderRepository:
    """SQLModel/PostgreSQL implementation of OrderRepositoryProtocol."""

    def __init__(self, session: Session, *, auto_commit: bool = True) -> None:
        self._session = session
        self._auto_commit = auto_commit

    def get_by_id(self, order_id: UUID, *, for_update: bool = False) -> Order | None:
        statement = select(OrderModel).where(OrderModel.id == order_id)
        if for_update:
            statement = statement.with_for_update()
        model = self._session.exec(statement).first()
        return order_model_to_domain(model) if model is not None else None

    def list_all(self) -> list[Order]:
        statement = select(OrderModel).order_by(OrderModel.created_at.desc())
        models = self._session.exec(statement).all()
        return [order_model_to_domain(model) for model in models]

    def list_by_customer(self, customer_id: UUID) -> list[Order]:
        statement = (
            select(OrderModel)
            .where(OrderModel.customer_id == customer_id)
            .order_by(OrderModel.created_at.desc())
        )
        models = self._session.exec(statement).all()
        return [order_model_to_domain(model) for model in models]

    def save(self, order: Order) -> Order:
        model = order_domain_to_model(order)
        self._session.add(model)
        if self._auto_commit:
            self._session.commit()
            self._session.refresh(model)
        else:
            self._session.flush()
        return order_model_to_domain(model)

    def update(self, order: Order) -> Order:
        model = self._session.get(OrderModel, order.id)
        if model is None:
            raise OrderNotFoundError(f"Order not found: {order.id}")

        model.status = order.status.value
        model.total = order.total

        existing_by_id = {item.id: item for item in model.items}
        updated_items = []
        for domain_item in order.items:
            if domain_item.id in existing_by_id:
                db_item = existing_by_id[domain_item.id]
                db_item.quantity = domain_item.quantity
                db_item.unit_price = domain_item.unit_price
                updated_items.append(db_item)
            else:
                updated_items.append(order_item_domain_to_model(domain_item))

        model.items = updated_items
        self._session.add(model)
        try:
            if self._auto_commit:
                self._session.commit()
                self._session.refresh(model)
            else:
                self._session.flush()
        except IntegrityError as exc:
            if _violated_constraint(exc) != _DUPLICATE_ITEM_CONSTRAINT:
                raise
            if self._auto_commit:
                self._session.rollback()
            raise ConcurrentModificationError(
                "The order was modified concurrently. Retry the request."
            ) from exc
        return order_model_to_domain(model)


def _violated_constraint(exc: IntegrityError) -> str | None:
    """Name of the PostgreSQL constraint behind an IntegrityError, if available."""
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)
