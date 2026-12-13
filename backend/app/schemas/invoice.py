from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator


class InvoiceItemInput(BaseModel):
    product_id: int | None = None
    item_name: str = Field(..., min_length=1, max_length=255)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)

    @field_validator("item_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Item name cannot be blank")
        return cleaned


class InvoiceCreate(BaseModel):
    invoice_number: str | None = Field(default=None, max_length=40)
    document_type: str = Field(default="ESTIMATION", min_length=1, max_length=40)
    invoice_date: date
    receiver_name: str = Field(..., min_length=1, max_length=200)
    sender_name: str = Field(default="Raju Fancy Stores", min_length=1, max_length=200)
    freight_label: str = Field(default="Freight", min_length=1, max_length=60)
    freight: Decimal = Field(default=Decimal("0.00"), ge=0)
    items: list[InvoiceItemInput] = Field(..., min_length=1)

    @field_validator("invoice_number")
    @classmethod
    def normalize_invoice_number(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("receiver_name", "sender_name", "document_type", "freight_label")
    @classmethod
    def strip_required_strings(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class InvoiceUpdate(InvoiceCreate):
    pass


class InvoiceItemResponse(BaseModel):
    id: int
    product_id: int | None
    item_name: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal
    serial_number: int

    model_config = {"from_attributes": True}


class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    document_type: str
    invoice_date: date
    receiver_name: str
    sender_name: str
    subtotal: Decimal
    freight_label: str
    freight: Decimal
    grand_total: Decimal
    drive_file_id: str | None = None
    drive_web_view_link: str | None = None
    drive_synced_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    items: list[InvoiceItemResponse]

    model_config = {"from_attributes": True}


class InvoiceSummaryResponse(BaseModel):
    id: int
    invoice_number: str
    document_type: str
    invoice_date: date
    receiver_name: str
    sender_name: str
    subtotal: Decimal
    freight_label: str
    freight: Decimal
    grand_total: Decimal
    item_count: int
    drive_file_id: str | None = None
    drive_web_view_link: str | None = None
    drive_synced_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class InvoiceListResponse(BaseModel):
    items: list[InvoiceSummaryResponse]
    total: int
    page: int
    page_size: int
