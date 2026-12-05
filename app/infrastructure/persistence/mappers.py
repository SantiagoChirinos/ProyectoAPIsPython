from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.persistence.models import UserModel


def user_model_to_domain(model: UserModel) -> User:
    """Map a UserModel persistence record to a pure User domain entity."""
    return User(
        id=model.id,
        email=model.email,
        password_hash=model.password_hash,
        role=UserRole(model.role),
        created_at=model.created_at,
    )


def user_domain_to_model(entity: User) -> UserModel:
    """Map a pure User domain entity to a UserModel persistence record."""
    return UserModel(
        id=entity.id,
        email=entity.email,
        password_hash=entity.password_hash,
        role=entity.role.value,
        created_at=entity.created_at,
    )

from app.domain.entities.product import Product
from app.infrastructure.persistence.models import ProductModel


def product_model_to_domain(model: ProductModel) -> Product:
    """Map a ProductModel persistence record to a pure Product domain entity."""
    return Product(
        id=model.id,
        name=model.name,
        description=model.description,
        price=model.price,
        available_stock=model.available_stock,
        created_at=model.created_at,
    )


def product_domain_to_model(entity: Product) -> ProductModel:
    """Map a pure Product domain entity to a ProductModel persistence record."""
    return ProductModel(
        id=entity.id,
        name=entity.name,
        description=entity.description,
        price=entity.price,
        available_stock=entity.available_stock,
        created_at=entity.created_at,
    )

from app.domain.entities.order import Order, OrderItem
from app.domain.enums import OrderStatus
from app.infrastructure.persistence.models import OrderItemModel, OrderModel


def order_item_model_to_domain(model: OrderItemModel) -> OrderItem:
    """Map an OrderItemModel persistence record to a pure OrderItem domain entity."""
    return OrderItem(
        id=model.id,
        order_id=model.order_id,
        product_id=model.product_id,
        quantity=model.quantity,
        unit_price=model.unit_price,
    )


def order_item_domain_to_model(entity: OrderItem) -> OrderItemModel:
    """Map a pure OrderItem domain entity to an OrderItemModel persistence record."""
    return OrderItemModel(
        id=entity.id,
        order_id=entity.order_id,
        product_id=entity.product_id,
        quantity=entity.quantity,
        unit_price=entity.unit_price,
    )


def order_model_to_domain(model: OrderModel) -> Order:
    """Map an OrderModel persistence record to a pure Order domain entity."""
    return Order(
        id=model.id,
        customer_id=model.customer_id,
        created_at=model.created_at,
        status=OrderStatus(model.status),
        items=[order_item_model_to_domain(item) for item in model.items],
        total=model.total,
    )


def order_domain_to_model(entity: Order) -> OrderModel:
    """Map a pure Order domain entity to an OrderModel persistence record."""
    return OrderModel(
        id=entity.id,
        customer_id=entity.customer_id,
        created_at=entity.created_at,
        status=entity.status.value,
        total=entity.total,
        items=[order_item_domain_to_model(item) for item in entity.items],
    )
