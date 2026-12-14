"""Add admin_pin_hash column to users table.

Revision ID: 0003_add_user_pin_hash
Revises: 0002_custom_invoice_fields
Create Date: 2026-12-14 18:25:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_add_user_pin_hash"
down_revision: Union[str, None] = "0002_custom_invoice_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("admin_pin_hash", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "admin_pin_hash")
