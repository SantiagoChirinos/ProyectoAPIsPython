from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.application.dtos.auth_dtos import AuthenticatedUser
from app.application.dtos.product_dtos import CreateProductInput, UpdateProductStockInput
from app.application.use_cases.products.create_product import CreateProductUseCase
from app.application.use_cases.products.get_product import GetProductUseCase
from app.application.use_cases.products.get_product_stock import GetProductStockUseCase
from app.application.use_cases.products.list_products import ListProductsUseCase
from app.application.use_cases.products.update_product_stock import UpdateProductStockUseCase
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import (
    get_create_product_use_case,
    get_get_product_stock_use_case,
    get_get_product_use_case,
    get_list_products_use_case,
    get_update_product_stock_use_case,
)
from app.infrastructure.http.auth_dependencies import get_current_user, require_roles
from app.infrastructure.http.schemas.products import (
    CreateProductRequest,
    ProductResponse,
    ProductStockResponse,
    UpdateProductStockRequest,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: CreateProductRequest,
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.ADMIN)),
    use_case: CreateProductUseCase = Depends(get_create_product_use_case),
) -> ProductResponse:
    """Create a new product (ADMIN only)."""
    output = use_case.execute(
        CreateProductInput(
            name=payload.name,
            description=payload.description,
            price=payload.price,
            available_stock=payload.available_stock,
        ),
        actor_role=current_user.role,
    )
    return ProductResponse(
        id=output.id,
        name=output.name,
        description=output.description,
        price=output.price,
        available_stock=output.available_stock,
        created_at=output.created_at,
    )


@router.get("", response_model=list[ProductResponse])
def list_products(
    _: AuthenticatedUser = Depends(get_current_user),
    use_case: ListProductsUseCase = Depends(get_list_products_use_case),
) -> list[ProductResponse]:
    """List all products (authenticated users)."""
    outputs = use_case.execute()
    return [
        ProductResponse(
            id=item.id,
            name=item.name,
            description=item.description,
            price=item.price,
            available_stock=item.available_stock,
            created_at=item.created_at,
        )
        for item in outputs
    ]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: UUID,
    _: AuthenticatedUser = Depends(get_current_user),
    use_case: GetProductUseCase = Depends(get_get_product_use_case),
) -> ProductResponse:
    """Retrieve a product by UUID (authenticated users)."""
    output = use_case.execute(product_id)
    return ProductResponse(
        id=output.id,
        name=output.name,
        description=output.description,
        price=output.price,
        available_stock=output.available_stock,
        created_at=output.created_at,
    )


@router.get("/{product_id}/stock", response_model=ProductStockResponse)
def get_product_stock(
    product_id: UUID,
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.ADMIN)),
    use_case: GetProductStockUseCase = Depends(get_get_product_stock_use_case),
) -> ProductStockResponse:
    """Retrieve stock availability for a product (ADMIN only)."""
    output = use_case.execute(product_id, actor_role=current_user.role)
    return ProductStockResponse(
        product_id=output.product_id,
        name=output.name,
        available_stock=output.available_stock,
        in_stock=output.in_stock,
    )


@router.patch("/{product_id}/stock", response_model=ProductStockResponse)
def update_product_stock(
    product_id: UUID,
    payload: UpdateProductStockRequest,
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.ADMIN)),
    use_case: UpdateProductStockUseCase = Depends(get_update_product_stock_use_case),
) -> ProductStockResponse:
    """Update available stock for a product (ADMIN only)."""
    output = use_case.execute(
        UpdateProductStockInput(
            product_id=product_id,
            available_stock=payload.available_stock,
        ),
        actor_role=current_user.role,
    )
    return ProductStockResponse(
        product_id=output.product_id,
        name=output.name,
        available_stock=output.available_stock,
        in_stock=output.in_stock,
    )
