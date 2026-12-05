from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.application.dtos.product_dtos import CreateProductInput, UpdateProductStockInput
from app.application.use_cases.products.create_product import CreateProductUseCase
from app.application.use_cases.products.get_product import GetProductUseCase
from app.application.use_cases.products.get_product_stock import GetProductStockUseCase
from app.application.use_cases.products.list_products import ListProductsUseCase
from app.application.use_cases.products.update_product_stock import UpdateProductStockUseCase
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, InvalidProductDataError, ProductNotFoundError
from tests.fakes.in_memory_auth import FixedClock
from tests.fakes.in_memory_products import InMemoryProductRepository


def test_create_product_allows_admin_and_rejects_customer() -> None:
    repo = InMemoryProductRepository()
    use_case = CreateProductUseCase(product_repository=repo, clock=FixedClock())

    created = use_case.execute(
        CreateProductInput(
            name="Laptop",
            description="14 inch",
            price=Decimal("1200.50"),
            available_stock=8,
        ),
        actor_role=UserRole.ADMIN,
    )

    assert isinstance(created.id, UUID)
    assert created.name == "Laptop"
    assert created.price == Decimal("1200.50")
    assert created.available_stock == 8

    with pytest.raises(ForbiddenRoleError):
        use_case.execute(
            CreateProductInput(
                name="Blocked",
                description=None,
                price=Decimal("10.00"),
                available_stock=1,
            ),
            actor_role=UserRole.CUSTOMER,
        )


def test_list_and_get_product_use_cases() -> None:
    repo = InMemoryProductRepository()
    creator = CreateProductUseCase(product_repository=repo, clock=FixedClock())
    created = creator.execute(
        CreateProductInput(
            name="USB-C Hub",
            description=None,
            price=Decimal("45.00"),
            available_stock=12,
        ),
        actor_role=UserRole.ADMIN,
    )

    items = ListProductsUseCase(product_repository=repo).execute()
    assert len(items) == 1
    assert items[0].id == created.id

    fetched = GetProductUseCase(product_repository=repo).execute(created.id)
    assert fetched.name == "USB-C Hub"

    with pytest.raises(ProductNotFoundError):
        GetProductUseCase(product_repository=repo).execute(uuid4())


def test_get_and_update_product_stock_admin_only() -> None:
    repo = InMemoryProductRepository()
    created = CreateProductUseCase(product_repository=repo, clock=FixedClock()).execute(
        CreateProductInput(
            name="Webcam",
            description=None,
            price=Decimal("75.00"),
            available_stock=0,
        ),
        actor_role=UserRole.ADMIN,
    )

    get_stock = GetProductStockUseCase(product_repository=repo)
    stock = get_stock.execute(created.id, actor_role=UserRole.ADMIN)
    assert stock.available_stock == 0
    assert stock.in_stock is False

    with pytest.raises(ForbiddenRoleError):
        get_stock.execute(created.id, actor_role=UserRole.CUSTOMER)

    update_stock = UpdateProductStockUseCase(product_repository=repo)
    updated = update_stock.execute(
        UpdateProductStockInput(product_id=created.id, available_stock=20),
        actor_role=UserRole.ADMIN,
    )
    assert updated.available_stock == 20
    assert updated.in_stock is True

    with pytest.raises(ForbiddenRoleError):
        update_stock.execute(
            UpdateProductStockInput(product_id=created.id, available_stock=5),
            actor_role=UserRole.CUSTOMER,
        )

    with pytest.raises(InvalidProductDataError):
        update_stock.execute(
            UpdateProductStockInput(product_id=created.id, available_stock=-1),
            actor_role=UserRole.ADMIN,
        )
