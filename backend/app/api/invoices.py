from datetime import date, datetime, timezone
import json
import logging
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.invoice import Invoice, InvoiceItem
from app.models.user import User
from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceListResponse,
    InvoiceResponse,
    InvoiceSummaryResponse,
    InvoiceUpdate,
)
from app.services.excel_generator import generate_invoice_excel
from app.services.google_drive import upload_invoice_pdf_to_drive
from app.services.invoice_calc import calculate_invoice_totals
from app.services.invoice_number import generate_next_invoice_number
from app.services.jpg_generator import generate_invoice_jpg
from app.services.pdf_generator import generate_invoice_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/invoices", tags=["Invoices"])


def _safe_filename(invoice_number: str, ext: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", invoice_number).strip() or "RFS_Invoice"
    return f"{cleaned}.{ext}"


def _invoice_to_dict(invoice: Invoice) -> dict:
    return {
        "id": invoice.id,
        "invoice_number": invoice.invoice_number,
        "document_type": invoice.document_type,
        "invoice_date": invoice.invoice_date,
        "receiver_name": invoice.receiver_name,
        "sender_name": invoice.sender_name,
        "subtotal": invoice.subtotal,
        "freight_label": invoice.freight_label,
        "freight": invoice.freight,
        "grand_total": invoice.grand_total,
        "items": [
            {
                "serial_number": item.serial_number,
                "product_id": item.product_id,
                "item_name": item.item_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "amount": item.amount,
            }
            for item in sorted(invoice.items, key=lambda i: i.serial_number)
        ],
    }


def _try_sync_drive(db: Session, user: User, invoice: Invoice) -> None:
    if not user.google_drive_tokens_enc:
        return
    try:
        data = _invoice_to_dict(invoice)
        pdf_bytes = generate_invoice_pdf(data)
        jpg_bytes = generate_invoice_jpg(data)
        upload_invoice_pdf_to_drive(db, user, invoice, pdf_bytes, jpg_bytes)
    except Exception as exc:
        logger.warning("Google Drive auto-sync skipped for %s: %s", invoice.invoice_number, exc)


@router.get("/next-number")
def get_next_invoice_number(
    invoice_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, str]:
    return {"invoice_number": generate_next_invoice_number(db, invoice_date)}


@router.get("/backup")
def export_full_backup(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    invoices = db.scalars(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .order_by(Invoice.id.asc())
    ).all()
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "invoice_count": len(invoices),
        "invoices": [
            InvoiceResponse.model_validate(inv).model_dump(mode="json") for inv in invoices
        ],
    }
    filename = f"RFS_Backup_{date.today().isoformat()}.json"
    return Response(
        content=json.dumps(payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceResponse:
    try:
        calc = calculate_invoice_totals(
            [item.model_dump() for item in payload.items],
            payload.freight,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    custom_num = payload.invoice_number
    if custom_num:
        existing = db.scalar(select(Invoice).where(Invoice.invoice_number == custom_num))
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invoice number '{custom_num}' already exists. Please use a unique number.",
            )

    last_err: Exception | None = None
    attempts = 1 if custom_num else 5
    for _ in range(attempts):
        inv_number = custom_num or generate_next_invoice_number(db, payload.invoice_date)
        invoice = Invoice(
            invoice_number=inv_number,
            document_type=payload.document_type,
            invoice_date=payload.invoice_date,
            receiver_name=payload.receiver_name,
            sender_name=payload.sender_name,
            subtotal=calc.subtotal,
            freight_label=payload.freight_label,
            freight=calc.freight,
            grand_total=calc.grand_total,
        )
        for ci in calc.items:
            invoice.items.append(
                InvoiceItem(
                    product_id=ci.product_id,
                    item_name=ci.item_name,
                    quantity=ci.quantity,
                    unit_price=ci.unit_price,
                    amount=ci.amount,
                    serial_number=ci.serial_number,
                )
            )
        db.add(invoice)
        try:
            db.commit()
            db.refresh(invoice)
            _try_sync_drive(db, current_user, invoice)
            db.refresh(invoice)
            return InvoiceResponse.model_validate(invoice)
        except IntegrityError as exc:
            db.rollback()
            last_err = exc
            if custom_num:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Invoice number '{custom_num}' already exists.",
                )

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"Could not allocate a unique invoice number: {last_err}",
    )


@router.get("", response_model=InvoiceListResponse)
def list_invoices(
    search: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> InvoiceListResponse:
    stmt = select(Invoice).options(selectinload(Invoice.items))
    count_stmt = select(func.count(Invoice.id))

    filters = []
    if search and search.strip():
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Invoice.invoice_number.ilike(term),
                Invoice.receiver_name.ilike(term),
                Invoice.document_type.ilike(term),
            )
        )
    if date_from is not None:
        filters.append(Invoice.invoice_date >= date_from)
    if date_to is not None:
        filters.append(Invoice.invoice_date <= date_to)

    for flt in filters:
        stmt = stmt.where(flt)
        count_stmt = count_stmt.where(flt)

    total = int(db.scalar(count_stmt) or 0)
    stmt = (
        stmt.order_by(desc(Invoice.invoice_date), desc(Invoice.created_at), desc(Invoice.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    invoices = db.scalars(stmt).all()

    summaries = [
        InvoiceSummaryResponse(
            id=inv.id,
            invoice_number=inv.invoice_number,
            document_type=inv.document_type,
            invoice_date=inv.invoice_date,
            receiver_name=inv.receiver_name,
            sender_name=inv.sender_name,
            subtotal=inv.subtotal,
            freight_label=inv.freight_label,
            freight=inv.freight,
            grand_total=inv.grand_total,
            item_count=len(inv.items),
            drive_file_id=inv.drive_file_id,
            drive_web_view_link=inv.drive_web_view_link,
            drive_synced_at=inv.drive_synced_at,
            created_at=inv.created_at,
            updated_at=inv.updated_at,
        )
        for inv in invoices
    ]
    return InvoiceListResponse(items=summaries, total=total, page=page, page_size=page_size)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> InvoiceResponse:
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return InvoiceResponse.model_validate(invoice)


@router.put("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(
    invoice_id: int,
    payload: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceResponse:
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    if payload.invoice_number and payload.invoice_number != invoice.invoice_number:
        dup = db.scalar(
            select(Invoice).where(
                Invoice.invoice_number == payload.invoice_number,
                Invoice.id != invoice_id,
            )
        )
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invoice number '{payload.invoice_number}' already exists. Please use a unique number.",
            )
        invoice.invoice_number = payload.invoice_number

    try:
        calc = calculate_invoice_totals(
            [item.model_dump() for item in payload.items],
            payload.freight,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    invoice.document_type = payload.document_type
    invoice.invoice_date = payload.invoice_date
    invoice.receiver_name = payload.receiver_name
    invoice.sender_name = payload.sender_name
    invoice.subtotal = calc.subtotal
    invoice.freight_label = payload.freight_label
    invoice.freight = calc.freight
    invoice.grand_total = calc.grand_total

    # Replace line items cleanly within the same transaction
    invoice.items.clear()
    db.flush()
    for ci in calc.items:
        invoice.items.append(
            InvoiceItem(
                product_id=ci.product_id,
                item_name=ci.item_name,
                quantity=ci.quantity,
                unit_price=ci.unit_price,
                amount=ci.amount,
                serial_number=ci.serial_number,
            )
        )

    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    _try_sync_drive(db, current_user, invoice)
    db.refresh(invoice)
    return InvoiceResponse.model_validate(invoice)


@router.post("/{invoice_id}/duplicate", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def duplicate_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceResponse:
    source = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    today = date.today()
    inv_number = generate_next_invoice_number(db, today)
    dup = Invoice(
        invoice_number=inv_number,
        document_type=source.document_type,
        invoice_date=today,
        receiver_name=source.receiver_name,
        sender_name=source.sender_name,
        subtotal=source.subtotal,
        freight_label=source.freight_label,
        freight=source.freight,
        grand_total=source.grand_total,
    )
    for item in sorted(source.items, key=lambda i: i.serial_number):
        dup.items.append(
            InvoiceItem(
                product_id=item.product_id,
                item_name=item.item_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=item.amount,
                serial_number=item.serial_number,
            )
        )
    db.add(dup)
    db.commit()
    db.refresh(dup)
    _try_sync_drive(db, current_user, dup)
    db.refresh(dup)
    return InvoiceResponse.model_validate(dup)


@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, str]:
    invoice = db.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    db.delete(invoice)
    db.commit()
    return {"message": "Invoice deleted successfully"}


@router.get("/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    pdf_bytes = generate_invoice_pdf(_invoice_to_dict(invoice))
    filename = _safe_filename(invoice.invoice_number, "pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{invoice_id}/jpg")
def download_invoice_jpg(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    jpg_bytes = generate_invoice_jpg(_invoice_to_dict(invoice))
    filename = _safe_filename(invoice.invoice_number, "jpg")
    return Response(
        content=jpg_bytes,
        media_type="image/jpeg",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{invoice_id}/excel")
def download_invoice_excel(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    xlsx_bytes = generate_invoice_excel(_invoice_to_dict(invoice))
    filename = _safe_filename(invoice.invoice_number, "xlsx")
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
