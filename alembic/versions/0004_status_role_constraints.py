"""add CHECK constraints for order status and user role

Revision ID: 0004_status_role_constraints
Revises: 0003_create_orders_tables
Create Date: 2026-12-07

El identificador de revisión se mantiene en 32 caracteres o menos porque
`alembic_version.version_num` es VARCHAR(32).

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "0004_status_role_constraints"
down_revision: Union[str, Sequence[str], None] = "0003_create_orders_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Restrict orders.status and users.role to the values defined in the domain enums."""
    op.create_check_constraint(
        "ck_orders_status_valid", "orders", "status IN ('PENDING', 'CONFIRMED')"
    )
    op.create_check_constraint("ck_users_role_valid", "users", "role IN ('ADMIN', 'CUSTOMER')")


def downgrade() -> None:
    """Drop the status and role CHECK constraints."""
    op.drop_constraint("ck_users_role_valid", "users", type_="check")
    op.drop_constraint("ck_orders_status_valid", "orders", type_="check")
