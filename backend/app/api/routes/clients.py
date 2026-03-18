"""
Client CRUD routes with search, filtering, pagination, and related invoice/payment lookups.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.models.user import User

router = APIRouter(prefix="/clients", tags=["Clients"])


# ---------------------------------------------------------------------------
# Schemas – aligned with Client DB model
# ---------------------------------------------------------------------------

class ClientBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    company_name: Optional[str] = Field(None, max_length=200)
    gst_number: Optional[str] = Field(None, max_length=20)
    pan_number: Optional[str] = Field(None, max_length=10)
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = Field(None, max_length=10)
    country: Optional[str] = "India"
    contact_person: Optional[str] = None
    notes: Optional[str] = None


class CreateClientRequest(ClientBase):
    pass


class UpdateClientRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    company_name: Optional[str] = Field(None, max_length=200)
    gst_number: Optional[str] = Field(None, max_length=20)
    pan_number: Optional[str] = Field(None, max_length=10)
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = Field(None, max_length=10)
    country: Optional[str] = None
    contact_person: Optional[str] = None
    notes: Optional[str] = None


class ClientResponse(BaseModel):
    id: UUID
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company_name: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = None
    contact_person: Optional[str] = None
    notes: Optional[str] = None
    total_revenue: Decimal = Decimal("0")
    created_at: datetime

    model_config = {"from_attributes": True}


class ClientDetailResponse(ClientResponse):
    outstanding_amount: Decimal = Decimal("0")
    invoice_count: int = 0


class ClientListResponse(BaseModel):
    items: List[ClientResponse]
    total: int
    page: int
    page_size: int


class InvoiceSummary(BaseModel):
    id: UUID
    invoice_number: str
    status: str
    total_amount: Decimal
    balance_due: Decimal
    issue_date: datetime
    due_date: datetime

    model_config = {"from_attributes": True}


class InvoiceListResponse(BaseModel):
    items: List[InvoiceSummary]
    total: int


class PaymentSummary(BaseModel):
    id: UUID
    amount: Decimal
    payment_date: datetime
    payment_method: Optional[str] = None
    reference: Optional[str] = None

    model_config = {"from_attributes": True}


class PaymentListResponse(BaseModel):
    items: List[PaymentSummary]
    total: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_client_or_404(
    db: AsyncSession, client_id: UUID, company_id: UUID
) -> Client:
    result = await db.execute(
        select(Client).where(
            Client.id == client_id,
            Client.company_id == company_id,
            Client.is_deleted == False,
        )
    )
    client = result.scalar_one_or_none()
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")
    return client


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=ClientListResponse,
    summary="List clients with search, filter, and pagination",
)
async def list_clients(
    search: Optional[str] = Query(None, max_length=200),
    city: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientListResponse:
    company_id = current_user.company_id
    base_filter = [Client.company_id == company_id, Client.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        base_filter.append(
            or_(
                Client.name.ilike(pattern),
                Client.email.ilike(pattern),
                Client.phone.ilike(pattern),
                Client.contact_person.ilike(pattern),
            )
        )
    if city:
        base_filter.append(Client.city == city)
    if state:
        base_filter.append(Client.state == state)
    if country:
        base_filter.append(Client.country == country)

    count_result = await db.execute(
        select(func.count(Client.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Client)
        .where(*base_filter)
        .order_by(Client.name.asc())
        .offset(offset)
        .limit(page_size)
    )
    clients = result.scalars().all()

    return ClientListResponse(
        items=[ClientResponse.model_validate(c) for c in clients],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new client",
)
async def create_client(
    payload: CreateClientRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    client = Client(
        **payload.model_dump(exclude_unset=True),
        company_id=current_user.company_id,
    )
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.get(
    "/{client_id}",
    response_model=ClientDetailResponse,
    summary="Get client detail with revenue stats",
)
async def get_client(
    client_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientDetailResponse:
    client = await _get_client_or_404(db, client_id, current_user.company_id)

    rev_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.company_id == current_user.company_id,
            Payment.client_id == client_id,
        )
    )
    total_revenue = rev_result.scalar()

    outstanding_result = await db.execute(
        select(func.coalesce(func.sum(Invoice.balance_due), 0)).where(
            Invoice.company_id == current_user.company_id,
            Invoice.client_id == client_id,
            Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            Invoice.is_deleted == False,
        )
    )
    outstanding_amount = outstanding_result.scalar()

    inv_count_result = await db.execute(
        select(func.count(Invoice.id)).where(
            Invoice.company_id == current_user.company_id,
            Invoice.client_id == client_id,
            Invoice.is_deleted == False,
        )
    )
    invoice_count = inv_count_result.scalar()

    data = ClientResponse.model_validate(client).model_dump()
    data.update(
        total_revenue=total_revenue,
        outstanding_amount=outstanding_amount,
        invoice_count=invoice_count,
    )
    return ClientDetailResponse(**data)


@router.put(
    "/{client_id}",
    response_model=ClientResponse,
    summary="Update a client",
)
async def update_client(
    client_id: UUID,
    payload: UpdateClientRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    client = await _get_client_or_404(db, client_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    for field, value in update_data.items():
        setattr(client, field, value)

    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.delete(
    "/{client_id}",
    response_model=MessageResponse,
    summary="Soft-delete a client",
)
async def delete_client(
    client_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    client = await _get_client_or_404(db, client_id, current_user.company_id)
    client.is_deleted = True
    await db.commit()
    return MessageResponse(message="Client deleted successfully.")


@router.get(
    "/{client_id}/invoices",
    response_model=InvoiceListResponse,
    summary="List invoices for a client",
)
async def list_client_invoices(
    client_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceListResponse:
    await _get_client_or_404(db, client_id, current_user.company_id)

    base_filter = [
        Invoice.company_id == current_user.company_id,
        Invoice.client_id == client_id,
        Invoice.is_deleted == False,
    ]

    count_result = await db.execute(
        select(func.count(Invoice.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Invoice)
        .where(*base_filter)
        .order_by(Invoice.issue_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    invoices = result.scalars().all()

    return InvoiceListResponse(
        items=[InvoiceSummary.model_validate(i) for i in invoices],
        total=total,
    )


@router.get(
    "/{client_id}/payments",
    response_model=PaymentListResponse,
    summary="List payments for a client",
)
async def list_client_payments(
    client_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentListResponse:
    await _get_client_or_404(db, client_id, current_user.company_id)

    base_filter = [
        Payment.company_id == current_user.company_id,
        Payment.client_id == client_id,
    ]

    count_result = await db.execute(
        select(func.count(Payment.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Payment)
        .where(*base_filter)
        .order_by(Payment.payment_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    payments = result.scalars().all()

    return PaymentListResponse(
        items=[PaymentSummary.model_validate(p) for p in payments],
        total=total,
    )
