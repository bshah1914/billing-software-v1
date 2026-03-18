"""
Public client portal routes authenticated via unique invoice tokens.
Allows clients to view invoices, download PDFs, and initiate payments.
"""

import io
import os
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.client import Client
from app.models.company import Company
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment
from app.services.payment_gateway_service import PaymentGatewayService
from app.services.pdf.pdf_service import PDFService

router = APIRouter(prefix="/portal", tags=["Client Portal"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class PortalLineItem(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class PortalCompany(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address_line1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = None
    logo_url: Optional[str] = None

    model_config = {"from_attributes": True}


class PortalInvoiceResponse(BaseModel):
    invoice_number: str
    status: str
    issue_date: str
    due_date: str
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    balance_due: Decimal
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: List[PortalLineItem]
    company: PortalCompany
    client_name: str


class InitiatePaymentRequest(BaseModel):
    amount: Optional[Decimal] = Field(
        None,
        gt=0,
        description="Amount to pay. Defaults to the full balance due.",
    )
    payment_method: str = Field(
        ...,
        pattern=r"^(razorpay|stripe|bank_transfer)$",
        description="Payment gateway to use.",
    )


class InitiatePaymentResponse(BaseModel):
    payment_url: Optional[str] = None
    order_id: Optional[str] = None
    amount: Decimal
    currency: str
    status: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_invoice_by_token(db: AsyncSession, token: str) -> Invoice:
    """Look up an invoice by its public access token."""
    result = await db.execute(
        select(Invoice).where(
            Invoice.portal_token == token,
            Invoice.is_deleted == False,
        )
    )
    invoice = result.scalar_one_or_none()
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found or link has expired.",
        )
    return invoice


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/{token}",
    response_model=PortalInvoiceResponse,
    summary="View invoice via portal link",
)
async def view_invoice(
    token: str,
    db: AsyncSession = Depends(get_db),
) -> PortalInvoiceResponse:
    """
    Public endpoint. Retrieve invoice details using a unique portal token.
    No authentication required.
    """
    invoice = await _get_invoice_by_token(db, token)

    # Fetch line items
    items_result = await db.execute(
        select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)
    )
    items = [PortalLineItem.model_validate(i) for i in items_result.scalars().all()]

    # Fetch company info
    company_result = await db.execute(
        select(Company).where(Company.id == invoice.company_id)
    )
    company = company_result.scalar_one_or_none()
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Company data unavailable.",
        )

    # Fetch client name
    client_result = await db.execute(
        select(Client.name).where(Client.id == invoice.client_id)
    )
    client_name = client_result.scalar_one_or_none() or "Unknown"

    return PortalInvoiceResponse(
        invoice_number=invoice.invoice_number,
        status=invoice.status,
        issue_date=invoice.issue_date.isoformat(),
        due_date=invoice.due_date.isoformat(),
        currency=invoice.currency,
        subtotal=invoice.subtotal,
        tax_amount=invoice.tax_amount,
        discount_amount=invoice.discount_amount,
        total_amount=invoice.total_amount,
        balance_due=invoice.balance_due,
        notes=invoice.notes,
        terms=invoice.terms,
        items=items,
        company=PortalCompany.model_validate(company),
        client_name=client_name,
    )


@router.get(
    "/{token}/pdf",
    summary="Download invoice PDF from portal",
    response_class=StreamingResponse,
)
async def download_portal_pdf(
    token: str,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Public endpoint. Generate and return the invoice PDF."""
    invoice = await _get_invoice_by_token(db, token)
    file_bytes = await PDFService.generate_invoice_pdf(db, invoice.id)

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
    "/{token}/pay",
    response_model=InitiatePaymentResponse,
    summary="Initiate payment for an invoice",
)
async def initiate_payment(
    token: str,
    payload: InitiatePaymentRequest,
    db: AsyncSession = Depends(get_db),
) -> InitiatePaymentResponse:
    """
    Public endpoint. Initiate an online payment for the invoice.
    Returns a payment URL or order ID depending on the gateway.
    """
    invoice = await _get_invoice_by_token(db, token)

    if invoice.status in ("paid", "cancelled", "draft"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment cannot be initiated on a {invoice.status} invoice.",
        )

    amount = payload.amount or invoice.balance_due

    if amount > invoice.balance_due:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Amount ({amount}) exceeds balance due ({invoice.balance_due}).",
        )

    try:
        if payload.payment_method == "razorpay":
            result = await PaymentGatewayService.create_razorpay_order(
                amount=amount,
                currency=invoice.currency,
                receipt=invoice.invoice_number,
                notes={"invoice_id": str(invoice.id)},
            )
        elif payload.payment_method == "stripe":
            result = await PaymentGatewayService.create_stripe_session(
                amount=amount,
                currency=invoice.currency,
                description=f"Invoice {invoice.invoice_number}",
                success_url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3001')}/payment-success",
                cancel_url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3001')}/payment-cancel",
            )
        else:
            return InitiatePaymentResponse(
                amount=amount,
                currency=invoice.currency,
                status="bank_transfer_pending",
            )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return InitiatePaymentResponse(
        payment_url=result.get("checkout_url"),
        order_id=result.get("order_id") or result.get("session_id"),
        amount=amount,
        currency=invoice.currency,
        status="initiated",
    )
