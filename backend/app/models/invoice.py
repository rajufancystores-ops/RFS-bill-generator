from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Invoice(Base):
    """Stored invoice header with monetary totals and optional Google Drive sync info."""

    __tablename__ = "invoices"
    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="ck_invoices_non_negative_subtotal"),
        CheckConstraint("freight >= 0", name="ck_invoices_non_negative_freight"),
        CheckConstraint("grand_total >= 0", name="ck_invoices_non_negative_grand_total"),
        Index("ix_invoices_date_created", "invoice_date", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(String(40), nullable=False, default="ESTIMATION")
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    receiver_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    sender_name: Mapped[str] = mapped_column(String(200), nullable=False, default="Raju Fancy Stores")
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    freight_label: Mapped[str] = mapped_column(String(60), nullable=False, default="Freight")
    freight: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    grand_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    drive_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    drive_web_view_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    drive_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    items: Mapped[list["InvoiceItem"]] = relationship(
        "InvoiceItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
        order_by="InvoiceItem.serial_number",
    )


class InvoiceItem(Base):
    """Historical snapshot of an invoice line item."""

    __tablename__ = "invoice_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_invoice_items_positive_qty"),
        CheckConstraint("unit_price >= 0", name="ck_invoice_items_non_negative_price"),
        CheckConstraint("amount >= 0", name="ck_invoice_items_non_negative_amount"),
        CheckConstraint("serial_number >= 1", name="ck_invoice_items_positive_serial"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    serial_number: Mapped[int] = mapped_column(Integer, nullable=False)

    invoice: Mapped["Invoice"] = relationship("Invoice", back_populates="items")
    product = relationship("Product", back_populates="invoice_items")
