from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.application.dtos.auth_dtos import AuthenticatedUser
from app.application.dtos.order_dtos import AddOrderItemInput
from app.application.use_cases.orders.add_order_item import AddOrderItemUseCase
from app.application.use_cases.orders.confirm_order import ConfirmOrderUseCase
from app.application.use_cases.orders.create_order import CreateOrderUseCase
from app.application.use_cases.orders.get_order import GetOrderUseCase
from app.application.use_cases.orders.list_orders import ListOrdersUseCase
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import (
    get_add_order_item_use_case,
    get_confirm_order_use_case,
    get_create_order_use_case,
    get_get_order_use_case,
    get_list_orders_use_case,
)
from app.infrastructure.http.auth_dependencies import get_current_user, require_roles
from app.infrastructure.http.schemas.orders import AddOrderItemRequest, OrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.CUSTOMER)),
    use_case: CreateOrderUseCase = Depends(get_create_order_use_case),
) -> OrderResponse:
    """Create a new empty PENDING order (CUSTOMER only)."""
    output = use_case.execute(customer_id=current_user.id, actor_role=current_user.role)
    return OrderResponse.from_output(output)


@router.get("", response_model=list[OrderResponse])
def list_orders(
    current_user: AuthenticatedUser = Depends(get_current_user),
    use_case: ListOrdersUseCase = Depends(get_list_orders_use_case),
) -> list[OrderResponse]:
    """List orders (CUSTOMER: own only; ADMIN: all)."""
    outputs = use_case.execute(actor_id=current_user.id, actor_role=current_user.role)
    return [OrderResponse.from_output(output) for output in outputs]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    use_case: GetOrderUseCase = Depends(get_get_order_use_case),
) -> OrderResponse:
    """Retrieve an order by UUID (CUSTOMER: own only; ADMIN: any)."""
    output = use_case.execute(
        order_id=order_id,
        actor_id=current_user.id,
        actor_role=current_user.role,
    )
    return OrderResponse.from_output(output)


@router.post("/{order_id}/items", response_model=OrderResponse)
def add_order_item(
    order_id: UUID,
    payload: AddOrderItemRequest,
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.CUSTOMER)),
    use_case: AddOrderItemUseCase = Depends(get_add_order_item_use_case),
) -> OrderResponse:
    """Add a product and quantity to the customer's PENDING order."""
    output = use_case.execute(
        AddOrderItemInput(
            order_id=order_id,
            product_id=payload.product_id,
            quantity=payload.quantity,
        ),
        actor_id=current_user.id,
        actor_role=current_user.role,
    )
    return OrderResponse.from_output(output)


@router.post("/{order_id}/confirm", response_model=OrderResponse)
def confirm_order(
    order_id: UUID,
    current_user: AuthenticatedUser = Depends(require_roles(UserRole.CUSTOMER)),
    use_case: ConfirmOrderUseCase = Depends(get_confirm_order_use_case),
) -> OrderResponse:
    """Confirm the customer's order and atomically deduct inventory."""
    output = use_case.execute(
        order_id=order_id,
        actor_id=current_user.id,
        actor_role=current_user.role,
    )
    return OrderResponse.from_output(output)
