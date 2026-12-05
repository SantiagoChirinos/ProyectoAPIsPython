from uuid import UUID

from sqlmodel import Session, select

from app.domain.entities.product import Product
from app.domain.exceptions import ProductNotFoundError
from app.infrastructure.persistence.mappers import product_domain_to_model, product_model_to_domain
from app.infrastructure.persistence.models import ProductModel


class SqlModelProductRepository:
    """SQLModel/PostgreSQL implementation of ProductRepositoryProtocol."""

    def __init__(self, session: Session, *, auto_commit: bool = True) -> None:
        self._session = session
        self._auto_commit = auto_commit

    def get_by_id(self, product_id: UUID, *, for_update: bool = False) -> Product | None:
        statement = select(ProductModel).where(ProductModel.id == product_id)
        if for_update:
            statement = statement.with_for_update()
        model = self._session.exec(statement).first()
        return product_model_to_domain(model) if model is not None else None

    def list_all(self) -> list[Product]:
        statement = select(ProductModel).order_by(ProductModel.created_at.desc())
        models = self._session.exec(statement).all()
        return [product_model_to_domain(model) for model in models]

    def save(self, product: Product) -> Product:
        model = product_domain_to_model(product)
        self._session.add(model)
        if self._auto_commit:
            self._session.commit()
            self._session.refresh(model)
        else:
            self._session.flush()
        return product_model_to_domain(model)

    def update(self, product: Product) -> Product:
        model = self._session.get(ProductModel, product.id)
        if model is None:
            raise ProductNotFoundError(f"Product not found: {product.id}")
        model.name = product.name
        model.description = product.description
        model.price = product.price
        model.available_stock = product.available_stock
        self._session.add(model)
        if self._auto_commit:
            self._session.commit()
            self._session.refresh(model)
        else:
            self._session.flush()
        return product_model_to_domain(model)
