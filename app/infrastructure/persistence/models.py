from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlmodel import Field, Relationship, SQLModel

from app.domain.enums import OrderStatus, UserRole


def _in_values(column: str, values: type[StrEnum]) -> str:
    """Construye `column IN ('A', 'B')` a partir de un enum del dominio."""
    allowed = ", ".join(f"'{member.value}'" for member in values)
    return f"{column} IN ({allowed})"


class UserModel(SQLModel, table=True):
    """SQLModel persistence table for users."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(_in_values("role", UserRole), name="ck_users_role_valid"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True, nullable=False)
    email: str = Field(sa_column=Column(String(255), unique=True, index=True, nullable=False))
    password_hash: str = Field(sa_column=Column(String(255), nullable=False))
    role: str = Field(sa_column=Column(String(32), nullable=False))
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))


class ProductModel(SQLModel, table=True):
    """SQLModel persistence table for products."""

    __tablename__ = "products"

    id: UUID = Field(default_factory=uuid4, primary_key=True, nullable=False)
    name: str = Field(sa_column=Column(String(200), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    price: Decimal = Field(sa_column=Column(Numeric(12, 2), nullable=False))
    available_stock: int = Field(sa_column=Column(Integer, nullable=False))
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))


class OrderModel(SQLModel, table=True):
    """SQLModel persistence table for customer orders."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(_in_values("status", OrderStatus), name="ck_orders_status_valid"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True, nullable=False)
    customer_id: UUID = Field(
        sa_column=Column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    )
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    status: str = Field(sa_column=Column(String(32), nullable=False))
    total: Decimal = Field(sa_column=Column(Numeric(12, 2), nullable=False))

    items: list["OrderItemModel"] = Relationship(
        back_populates="order",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class OrderItemModel(SQLModel, table=True):
    """SQLModel persistence table for order line items."""

    __tablename__ = "order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_order_items_order_product"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True, nullable=False)
    order_id: UUID = Field(
        sa_column=Column(ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False)
    )
    product_id: UUID = Field(
        sa_column=Column(ForeignKey("products.id", ondelete="RESTRICT"), index=True, nullable=False)
    )
    quantity: int = Field(sa_column=Column(Integer, nullable=False))
    unit_price: Decimal = Field(sa_column=Column(Numeric(12, 2), nullable=False))

    order: OrderModel | None = Relationship(back_populates="items")
