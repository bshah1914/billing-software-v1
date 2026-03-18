"""
Payment routes for listing, recording, updating, and deleting payments.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.models.user import User

router = APIRouter(prefix="/payments", tags=["Payments"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreatePaymentRequest(BaseModel):
    invoice_id: UUID
    amount: Decimal = Field(..., gt=0)
    payment_date: date
    payment_method: Optional[str] = Field(None, max_length=50)
    reference: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class UpdatePaymentRequest(BaseModel):
    amount: Optional[Decimal] = Field(None, gt=0)
    payment_date: Optional[date] = None
    payment_method: Optional[str] = Field(None, max_length=50)
    reference: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class PaymentResponse(BaseModel):
    id: UUID
    invoice_id: Optional[UUID] = None
    client_id: Optional[UUID] = None
    amount: Decimal
    payment_date: date
    payment_method: Optional[str] = None
    reference: Optional[str] = None
    notes: Optional[str] = None
    recorded_by: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class PaymentDetailResponse(PaymentResponse):
    invoice_number: Optional[str] = None
    client_name: Optional[str] = None


class PaymentListResponse(BaseModel):
    items: List[PaymentDetailResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_payment_or_404(
    db: AsyncSession, payment_id: UUID, company_id: UUID
) -> Payment:
    result = await db.execute(
        select(Payment).where(
            Payment.id == payment_id,
            Payment.company_id == company_id,
        )
    )
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found.")
    return payment


async def _recalculate_invoice_balance(db: AsyncSession, invoice: Invoice) -> None:
    """Recalculate the invoice balance_due and status from all its payments."""
    paid_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.invoice_id == invoice.id,
        )
    )
    paid = paid_result.scalar()
    invoice.balance_due = invoice.total_amount - paid

    if invoice.balance_due <= 0:
        invoice.balance_due = Decimal("0")
        invoice.status = "paid"
    elif paid > 0:
        invoice.status = "partially_paid"
    else:
        invoice.status = "sent"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=PaymentListResponse,
    summary="List payments with filters and pagination",
)
async def list_payments(
    client_id: Optional[UUID] = Query(None),
    invoice_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    payment_method: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentListResponse:
    """Return a paginated list of payments with optional filters."""
    company_id = current_user.company_id
    filters = [Payment.company_id == company_id]

    if client_id:
        filters.append(Payment.client_id == client_id)
    if invoice_id:
        filters.append(Payment.invoice_id == invoice_id)
    if date_from:
        filters.append(Payment.payment_date >= date_from)
    if date_to:
        filters.append(Payment.payment_date <= date_to)
    if payment_method:
        filters.append(Payment.payment_method == payment_method)

    count_result = await db.execute(
        select(func.count(Payment.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Payment)
        .where(*filters)
        .order_by(Payment.payment_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    payments = result.scalars().all()

    items: List[PaymentDetailResponse] = []
    for p in payments:
        inv_result = await db.execute(
            select(Invoice.invoice_number).where(Invoice.id == p.invoice_id)
        )
        invoice_number = inv_result.scalar_one_or_none()

        from app.models.client import Client
        client_result = await db.execute(
            select(Client.name).where(Client.id == p.client_id)
        )
        client_name = client_result.scalar_one_or_none()

        data = PaymentResponse.model_validate(p).model_dump()
        data["invoice_number"] = invoice_number
        data["client_name"] = client_name
        items.append(PaymentDetailResponse(**data))

    return PaymentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a new payment",
)
async def create_payment(
    payload: CreatePaymentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentResponse:
    """Record a payment against an invoice."""
    # Validate invoice
    inv_result = await db.execute(
        select(Invoice).where(
            Invoice.id == payload.invoice_id,
            Invoice.company_id == current_user.company_id,
            Invoice.is_deleted == False,
        )
    )
    invoice = inv_result.scalar_one_or_none()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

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
    await db.refresh(payment)
    return PaymentResponse.model_validate(payment)


@router.get(
    "/{payment_id}",
    response_model=PaymentDetailResponse,
    summary="Get payment detail",
)
async def get_payment(
    payment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentDetailResponse:
    """Return detailed information for a single payment."""
    payment = await _get_payment_or_404(db, payment_id, current_user.company_id)

    inv_result = await db.execute(
        select(Invoice.invoice_number).where(Invoice.id == payment.invoice_id)
    )
    invoice_number = inv_result.scalar_one_or_none()

    from app.models.client import Client
    client_result = await db.execute(
        select(Client.name).where(Client.id == payment.client_id)
    )
    client_name = client_result.scalar_one_or_none()

    data = PaymentResponse.model_validate(payment).model_dump()
    data["invoice_number"] = invoice_number
    data["client_name"] = client_name
    return PaymentDetailResponse(**data)


@router.put(
    "/{payment_id}",
    response_model=PaymentResponse,
    summary="Update a payment",
)
async def update_payment(
    payment_id: UUID,
    payload: UpdatePaymentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentResponse:
    """Update mutable fields on a payment and recalculate the invoice balance."""
    payment = await _get_payment_or_404(db, payment_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    old_amount = payment.amount

    for field, value in update_data.items():
        setattr(payment, field, value)

    # Recalculate invoice balance if amount changed
    if "amount" in update_data and update_data["amount"] != old_amount:
        inv_result = await db.execute(
            select(Invoice).where(Invoice.id == payment.invoice_id)
        )
        invoice = inv_result.scalar_one_or_none()
        if invoice:
            await _recalculate_invoice_balance(db, invoice)

    await db.commit()
    await db.refresh(payment)
    return PaymentResponse.model_validate(payment)


@router.delete(
    "/{payment_id}",
    response_model=MessageResponse,
    summary="Delete a payment",
)
async def delete_payment(
    payment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Delete a payment and recalculate the associated invoice balance."""
    payment = await _get_payment_or_404(db, payment_id, current_user.company_id)

    invoice_id = payment.invoice_id
    db.delete(payment)
    await db.flush()

    # Recalculate invoice balance
    inv_result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id)
    )
    invoice = inv_result.scalar_one_or_none()
    if invoice:
        await _recalculate_invoice_balance(db, invoice)

    await db.commit()
    return MessageResponse(message="Payment deleted successfully.")
