"""Add document_type and freight_label columns to invoices.

Revision ID: 0002_custom_invoice_fields
Revises: 0001_initial_schema
Create Date: 2026-12-13 15:50:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_custom_invoice_fields"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "invoices",
        sa.Column(
            "document_type",
            sa.String(length=40),
            nullable=False,
            server_default="INVOICE",
        ),
    )
    op.add_column(
        "invoices",
        sa.Column(
            "freight_label",
            sa.String(length=60),
            nullable=False,
            server_default="Freight",
        ),
    )


def downgrade() -> None:
    op.drop_column("invoices", "freight_label")
    op.drop_column("invoices", "document_type")
