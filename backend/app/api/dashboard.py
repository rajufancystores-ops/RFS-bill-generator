from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.invoice import Invoice
from app.models.product import Product
from app.models.user import User
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    RecentCustomerItem,
    RecentInvoiceItem,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DashboardSummaryResponse:
    today = date.today()

    total_invoices = db.scalar(select(func.count(Invoice.id))) or 0
    total_sales = db.scalar(select(func.coalesce(func.sum(Invoice.grand_total), 0))) or Decimal("0.00")

    today_invoices = (
        db.scalar(select(func.count(Invoice.id)).where(Invoice.invoice_date == today)) or 0
    )
    today_sales = db.scalar(
        select(func.coalesce(func.sum(Invoice.grand_total), 0)).where(
            Invoice.invoice_date == today
        )
    ) or Decimal("0.00")

    total_products = (
        db.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
    )

    recent_invs = db.scalars(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .order_by(desc(Invoice.created_at), desc(Invoice.id))
        .limit(6)
    ).all()

    recent_invoice_items = [
        RecentInvoiceItem(
            id=inv.id,
            invoice_number=inv.invoice_number,
            invoice_date=inv.invoice_date,
            receiver_name=inv.receiver_name,
            grand_total=inv.grand_total,
            item_count=len(inv.items),
            drive_file_id=inv.drive_file_id,
            created_at=inv.created_at,
        )
        for inv in recent_invs
    ]

    customer_rows = db.execute(
        select(
            Invoice.receiver_name,
            func.count(Invoice.id).label("inv_count"),
            func.coalesce(func.sum(Invoice.grand_total), 0).label("total_spent"),
            func.max(Invoice.invoice_date).label("last_date"),
        )
        .group_by(Invoice.receiver_name)
        .order_by(desc("last_date"), desc("total_spent"))
        .limit(6)
    ).all()

    recent_customers = [
        RecentCustomerItem(
            receiver_name=row.receiver_name,
            invoice_count=int(row.inv_count),
            total_spent=Decimal(str(row.total_spent)),
            last_invoice_date=row.last_date,
        )
        for row in customer_rows
    ]

    return DashboardSummaryResponse(
        total_invoices=int(total_invoices),
        total_sales=Decimal(str(total_sales)),
        today_invoices=int(today_invoices),
        today_sales=Decimal(str(today_sales)),
        total_products=int(total_products),
        recent_invoices=recent_invoice_items,
        recent_customers=recent_customers,
    )
