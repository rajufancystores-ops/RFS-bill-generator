from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel


class RecentInvoiceItem(BaseModel):
    id: int
    invoice_number: str
    invoice_date: date
    receiver_name: str
    grand_total: Decimal
    item_count: int
    drive_file_id: str | None = None
    created_at: datetime


class RecentCustomerItem(BaseModel):
    receiver_name: str
    invoice_count: int
    total_spent: Decimal
    last_invoice_date: date


class DashboardSummaryResponse(BaseModel):
    total_invoices: int
    total_sales: Decimal
    today_invoices: int
    today_sales: Decimal
    total_products: int
    recent_invoices: list[RecentInvoiceItem]
    recent_customers: list[RecentCustomerItem]
