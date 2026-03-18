"""
Invoice routes: full CRUD, sending, duplicating, PDF generation, payment recording,
next-number generation, and recurring invoice processing.
"""

import os
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment
from app.models.user import User
from app.services.notifications.notification_service import NotificationService as EmailService
from app.services.invoices.invoice_service import InvoiceService
from app.services.pdf.pdf_service import PDFService

router = APIRouter(prefix="/invoices", tags=["Invoices"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class InvoiceItemCreate(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)


class CreateInvoiceRequest(BaseModel):
    client_id: UUID
    issue_date: date
    due_date: date
    currency: str = Field(default="INR", max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    is_recurring: bool = False
    recurring_interval: Optional[str] = Field(None, pattern=r"^(weekly|monthly|quarterly|half_yearly|yearly)$")
    items: List[InvoiceItemCreate] = Field(..., min_length=1)


class UpdateInvoiceRequest(BaseModel):
    client_id: Optional[UUID] = None
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    is_recurring: Optional[bool] = None
    recurring_interval: Optional[str] = Field(None, pattern=r"^(weekly|monthly|quarterly|half_yearly|yearly)$")
    items: Optional[List[InvoiceItemCreate]] = None


class InvoiceItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class PaymentSummary(BaseModel):
    id: UUID
    amount: Decimal
    payment_date: date
    payment_method: Optional[str] = None
    reference: Optional[str] = None

    model_config = {"from_attributes": True}


class InvoiceResponse(BaseModel):
    id: UUID
    invoice_number: str
    client_id: UUID
    client_name: Optional[str] = None
    status: str
    issue_date: date
    due_date: date
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    balance_due: Decimal
    notes: Optional[str] = None
    terms: Optional[str] = None
    is_recurring: bool
    recurring_interval: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InvoiceDetailResponse(InvoiceResponse):
    items: List[InvoiceItemResponse] = []
    payments: List[PaymentSummary] = []


class InvoiceListResponse(BaseModel):
    items: List[InvoiceResponse]
    total: int
    page: int
    page_size: int


class RecordPaymentRequest(BaseModel):
    amount: Decimal = Field(..., gt=0)
    payment_date: date
    payment_method: Optional[str] = Field(None, max_length=50)
    reference: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class NextNumberResponse(BaseModel):
    next_number: str


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_invoice_or_404(
    db: AsyncSession, invoice_id: UUID, company_id: UUID
) -> Invoice:
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.company_id == company_id,
            Invoice.is_deleted == False,
        )
    )
    invoice = result.unique().scalar_one_or_none()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")
    return invoice


def _calculate_line_total(item: InvoiceItemCreate) -> Decimal:
    """Calculate the total for a single invoice line including tax and discount."""
    base = item.quantity * item.unit_price
    discount = base * item.discount_percent / Decimal("100")
    after_discount = base - discount
    tax = after_discount * item.tax_rate / Decimal("100")
    return (after_discount + tax).quantize(Decimal("0.01"))


async def _create_items(
    db: AsyncSession,
    invoice: Invoice,
    items: List[InvoiceItemCreate],
) -> None:
    """Create invoice line items and update invoice totals."""
    subtotal = Decimal("0")
    tax_total = Decimal("0")
    discount_total = Decimal("0")

    for item_data in items:
        base = item_data.quantity * item_data.unit_price
        discount = base * item_data.discount_percent / Decimal("100")
        after_discount = base - discount
        tax = after_discount * item_data.tax_rate / Decimal("100")
        line_total = (after_discount + tax).quantize(Decimal("0.01"))

        subtotal += after_discount.quantize(Decimal("0.01"))
        tax_total += tax.quantize(Decimal("0.01"))
        discount_total += discount.quantize(Decimal("0.01"))

        line_item = InvoiceItem(
            invoice_id=invoice.id,
            product_id=item_data.product_id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            tax_rate=item_data.tax_rate,
            discount_percent=item_data.discount_percent,
            line_total=line_total,
        )
        db.add(line_item)

    invoice.subtotal = subtotal
    invoice.tax_amount = tax_total
    invoice.discount_amount = discount_total
    invoice.total_amount = subtotal + tax_total
    invoice.balance_due = invoice.total_amount


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/next-number",
    response_model=NextNumberResponse,
    summary="Get the next available invoice number",
)
async def get_next_number(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NextNumberResponse:
    """Generate the next sequential invoice number for the company."""
    next_number = await InvoiceService.get_next_number(db, current_user.company_id)
    return NextNumberResponse(next_number=next_number)


@router.get(
    "/pdf-themes",
    summary="List available PDF themes",
)
async def list_pdf_themes():
    """Return available invoice PDF themes."""
    return {"themes": PDFService.get_available_themes()}


@router.get(
    "",
    response_model=InvoiceListResponse,
    summary="List invoices with filters and pagination",
)
async def list_invoices(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceListResponse:
    """Return a paginated list of invoices with optional status, date, and client filters."""
    company_id = current_user.company_id
    filters = [Invoice.company_id == company_id, Invoice.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        filters.append(
            or_(
                Invoice.invoice_number.ilike(pattern),
            )
        )
    if status_filter:
        filters.append(Invoice.status == status_filter)
    if client_id:
        filters.append(Invoice.client_id == client_id)
    if date_from:
        filters.append(Invoice.issue_date >= date_from)
    if date_to:
        filters.append(Invoice.issue_date <= date_to)

    count_result = await db.execute(
        select(func.count(Invoice.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Invoice)
        .where(*filters)
        .order_by(Invoice.issue_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    invoices = result.unique().scalars().all()

    # Batch-fetch client names
    inv_client_ids = list({inv.client_id for inv in invoices if inv.client_id})
    client_names: dict = {}
    if inv_client_ids:
        cn_result = await db.execute(
            select(Client.id, Client.name).where(Client.id.in_(inv_client_ids))
        )
        client_names = {r.id: r.name for r in cn_result.all()}

    items: List[InvoiceResponse] = []
    for inv in invoices:
        data = InvoiceResponse.model_validate(inv).model_dump()
        data["client_name"] = client_names.get(inv.client_id)
        items.append(InvoiceResponse(**data))

    return InvoiceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=InvoiceDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new invoice",
)
async def create_invoice(
    payload: CreateInvoiceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceDetailResponse:
    """Create an invoice with line items. Calculates subtotals, tax, and totals automatically."""
    # Validate client belongs to company
    client_result = await db.execute(
        select(Client).where(
            Client.id == payload.client_id,
            Client.company_id == current_user.company_id,
            Client.is_deleted == False,
        )
    )
    client = client_result.scalar_one_or_none()
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    if payload.due_date < payload.issue_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Due date must be on or after the issue date.",
        )

    invoice_number = await InvoiceService.get_next_number(db, current_user.company_id)

    invoice = Invoice(
        invoice_number=invoice_number,
        company_id=current_user.company_id,
        client_id=payload.client_id,
        status="draft",
        issue_date=payload.issue_date,
        due_date=payload.due_date,
        currency=payload.currency,
        notes=payload.notes,
        terms=payload.terms,
        is_recurring=payload.is_recurring,
        recurring_interval=payload.recurring_interval,
        subtotal=Decimal("0"),
        tax_amount=Decimal("0"),
        discount_amount=Decimal("0"),
        total_amount=Decimal("0"),
        balance_due=Decimal("0"),
        created_by=current_user.id,
    )
    db.add(invoice)
    await db.flush()

    await _create_items(db, invoice, payload.items)

    await db.commit()
    await db.refresh(invoice)

    return await _build_invoice_detail(db, invoice)


@router.get(
    "/{invoice_id}",
    response_model=InvoiceDetailResponse,
    summary="Get invoice detail with items and payments",
)
async def get_invoice(
    invoice_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceDetailResponse:
    """Return full invoice detail including line items and associated payments."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)
    return await _build_invoice_detail(db, invoice)


@router.put(
    "/{invoice_id}",
    response_model=InvoiceDetailResponse,
    summary="Update an invoice and its items",
)
async def update_invoice(
    invoice_id: UUID,
    payload: UpdateInvoiceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceDetailResponse:
    """
    Update invoice header fields and optionally replace all line items.
    Only draft invoices can have their items replaced.
    """
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    if payload.items is not None and invoice.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Line items can only be modified on draft invoices.",
        )

    update_data = payload.model_dump(exclude_unset=True, exclude={"items"})

    if payload.client_id:
        client_result = await db.execute(
            select(Client).where(
                Client.id == payload.client_id,
                Client.company_id == current_user.company_id,
                Client.is_deleted == False,
            )
        )
        if client_result.scalar_one_or_none() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    for field, value in update_data.items():
        setattr(invoice, field, value)

    issue = payload.issue_date or invoice.issue_date
    due = payload.due_date or invoice.due_date
    if due < issue:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Due date must be on or after the issue date.",
        )

    if payload.items is not None:
        # Delete existing items
        existing_items_result = await db.execute(
            select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)
        )
        for item in existing_items_result.scalars().all():
            db.delete(item)
        await db.flush()

        await _create_items(db, invoice, payload.items)

        # Recalculate balance_due considering existing payments
        paid_result = await db.execute(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.invoice_id == invoice.id,
            )
        )
        paid_amount = paid_result.scalar()
        invoice.balance_due = invoice.total_amount - paid_amount

    await db.commit()
    await db.refresh(invoice)
    return await _build_invoice_detail(db, invoice)


@router.delete(
    "/{invoice_id}",
    response_model=MessageResponse,
    summary="Soft-delete an invoice",
)
async def delete_invoice(
    invoice_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Soft-delete an invoice. Paid invoices cannot be deleted."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    if invoice.status == "paid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paid invoices cannot be deleted.",
        )

    invoice.is_deleted = True
    await db.commit()
    return MessageResponse(message="Invoice deleted successfully.")


@router.post(
    "/{invoice_id}/send",
    response_model=MessageResponse,
    summary="Send invoice via email",
)
async def send_invoice(
    invoice_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Generate a PDF and email the invoice to the client."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    client_result = await db.execute(
        select(Client).where(Client.id == invoice.client_id)
    )
    client = client_result.scalar_one_or_none()
    if client is None or not client.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client does not have an email address.",
        )

    pdf_bytes = await PDFService.generate_invoice_pdf(db, invoice)

    background_tasks.add_task(
        EmailService.send_invoice_email,
        recipient=client.email,
        client_name=client.name,
        invoice_number=invoice.invoice_number,
        pdf_data=pdf_bytes,
    )

    if invoice.status == "draft":
        invoice.status = "sent"
        await db.commit()

    return MessageResponse(message=f"Invoice {invoice.invoice_number} sent to {client.email}.")


@router.post(
    "/{invoice_id}/duplicate",
    response_model=InvoiceDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate an invoice",
)
async def duplicate_invoice(
    invoice_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceDetailResponse:
    """Create a copy of the specified invoice with a new number and draft status."""
    source = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    new_number = await InvoiceService.get_next_number(db, current_user.company_id)
    today = date.today()

    new_invoice = Invoice(
        invoice_number=new_number,
        company_id=current_user.company_id,
        client_id=source.client_id,
        status="draft",
        issue_date=today,
        due_date=today + (source.due_date - source.issue_date),
        currency=source.currency,
        notes=source.notes,
        terms=source.terms,
        is_recurring=False,
        subtotal=source.subtotal,
        tax_amount=source.tax_amount,
        discount_amount=source.discount_amount,
        total_amount=source.total_amount,
        balance_due=source.total_amount,
        created_by=current_user.id,
    )
    db.add(new_invoice)
    await db.flush()

    # Copy line items
    items_result = await db.execute(
        select(InvoiceItem).where(InvoiceItem.invoice_id == source.id)
    )
    for item in items_result.scalars().all():
        new_item = InvoiceItem(
            invoice_id=new_invoice.id,
            product_id=item.product_id,
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
            tax_rate=item.tax_rate,
            discount_percent=item.discount_percent,
            line_total=item.line_total,
        )
        db.add(new_item)

    await db.commit()
    await db.refresh(new_invoice)
    return await _build_invoice_detail(db, new_invoice)


@router.get(
    "/{invoice_id}/pdf",
    summary="Download invoice as PDF",
    response_class=StreamingResponse,
)
async def download_pdf(
    invoice_id: UUID,
    theme: str = Query("classic", description="PDF theme: classic, purple, dark, green, orange"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Generate and return the invoice as a PDF file."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)
    file_bytes = await PDFService.generate_invoice_pdf(db, invoice.id, theme=theme)

    import io
    # Detect if it's a PDF or HTML fallback
    is_pdf = file_bytes[:5] == b'%PDF-'
    media_type = "application/pdf" if is_pdf else "text/html"
    ext = "pdf" if is_pdf else "html"

    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="invoice-{invoice.invoice_number}.{ext}"'
        },
    )


@router.post(
    "/{invoice_id}/record-payment",
    response_model=InvoiceDetailResponse,
    summary="Record a payment against an invoice",
)
async def record_payment(
    invoice_id: UUID,
    payload: RecordPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceDetailResponse:
    """Record a payment against the invoice and update the balance due."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    if invoice.status in ("draft", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot record payment on a {invoice.status} invoice.",
        )

    if payload.amount > invoice.balance_due:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment amount ({payload.amount}) exceeds balance due ({invoice.balance_due}).",
        )

    payment = Payment(
        company_id=current_user.company_id,
        invoice_id=invoice.id,
        client_id=invoice.client_id,
        amount=payload.amount,
        payment_date=payload.payment_date,
        payment_method=payload.payment_method,
        reference=payload.reference,
        notes=payload.notes,
        recorded_by=current_user.id,
    )
    db.add(payment)

    invoice.balance_due -= payload.amount
    if invoice.balance_due <= 0:
        invoice.balance_due = Decimal("0")
        invoice.status = "paid"
    else:
        invoice.status = "partially_paid"

    await db.commit()
    await db.refresh(invoice)
    return await _build_invoice_detail(db, invoice)


@router.post(
    "/recurring/process",
    response_model=MessageResponse,
    summary="Process recurring invoices",
)
async def process_recurring(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Scan for recurring invoices due for generation and create new invoice copies.
    Typically called by a cron job but can be triggered manually.
    """
    if current_user.role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    count = await InvoiceService.process_recurring_invoices(db, current_user.company_id)
    return MessageResponse(message=f"Processed {count} recurring invoice(s).")


@router.post(
    "/{invoice_id}/share-whatsapp",
    summary="Get WhatsApp share URL for an invoice",
)
async def share_whatsapp(
    invoice_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return a WhatsApp wa.me URL with a pre-filled message for this invoice."""
    invoice = await _get_invoice_or_404(db, invoice_id, current_user.company_id)

    client_result = await db.execute(
        select(Client).where(Client.id == invoice.client_id)
    )
    client = client_result.scalar_one_or_none()
    if client is None or not client.phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client does not have a phone number.",
        )

    portal_link = f"{os.getenv('BASE_URL', 'http://localhost:8000')}/invoices/{invoice.id}/pdf"

    from app.services.notifications.notification_service import NotificationService
    whatsapp_url = NotificationService.send_whatsapp_invoice(
        phone=client.phone,
        invoice_number=invoice.invoice_number,
        total_amount=float(invoice.total_amount),
        client_name=client.name,
        portal_link=portal_link,
    )

    return {"whatsapp_url": whatsapp_url, "message": "WhatsApp share link generated."}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _build_invoice_detail(db: AsyncSession, invoice: Invoice) -> InvoiceDetailResponse:
    """Assemble a full invoice response including items and payments."""
    items_result = await db.execute(
        select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)
    )
    items = [InvoiceItemResponse.model_validate(i) for i in items_result.scalars().all()]

    payments_result = await db.execute(
        select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.payment_date.desc())
    )
    payments = [PaymentSummary.model_validate(p) for p in payments_result.scalars().all()]

    # Get client name
    client_name = None
    if invoice.client_id:
        client_result = await db.execute(
            select(Client.name).where(Client.id == invoice.client_id)
        )
        client_name = client_result.scalar_one_or_none()

    data = InvoiceResponse.model_validate(invoice).model_dump()
    data["client_name"] = client_name
    data["items"] = items
    data["payments"] = payments
    return InvoiceDetailResponse(**data)
