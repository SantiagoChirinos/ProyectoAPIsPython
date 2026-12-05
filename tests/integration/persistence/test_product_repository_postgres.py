from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.domain.entities.product import Product
from app.domain.exceptions import ProductNotFoundError
from app.infrastructure.config.database import get_engine
from app.infrastructure.persistence.models import ProductModel
from app.infrastructure.persistence.repositories.product_repository import SqlModelProductRepository


def _postgres_is_reachable() -> bool:
    try:
        with Session(get_engine()) as session:
            session.exec(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.mark.skipif(not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env")
def test_sqlmodel_product_repository_crud_and_for_update_on_postgres() -> None:
    product_id = uuid4()
    with Session(get_engine()) as session:
        repo = SqlModelProductRepository(session=session)
        try:
            created = repo.save(
                Product(
                    id=product_id,
                    name="PG Mechanical Keyboard",
                    description="Tactile switches",
                    price=Decimal("129.99"),
                    available_stock=10,
                    created_at=datetime.now(timezone.utc),
                )
            )
            assert created.id == product_id

            fetched = repo.get_by_id(product_id, for_update=True)
            assert fetched is not None
            assert fetched.price == Decimal("129.99")

            fetched.update_stock(25)
            updated = repo.update(fetched)
            assert updated.available_stock == 25

            all_products = repo.list_all()
            assert any(p.id == product_id for p in all_products)

            with pytest.raises(ProductNotFoundError):
                repo.update(
                    Product(
                        id=uuid4(),
                        name="Ghost",
                        description=None,
                        price=Decimal("1.00"),
                        available_stock=0,
                        created_at=datetime.now(timezone.utc),
                    )
                )
        finally:
            record = session.get(ProductModel, product_id)
            if record is not None:
                session.delete(record)
                session.commit()
