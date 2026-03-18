"""
Proforma Invoice routes: full CRUD, convert-to-invoice.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.proforma_invoice import ProformaInvoice
from app.models.proforma_item import ProformaItem
from app.models.user import User
from app.services.invoices.invoice_service import InvoiceService

router = APIRouter(prefix="/proforma-invoices", tags=["Proforma Invoices"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ProformaItemCreate(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)


class CreateProformaRequest(BaseModel):
    client_id: UUID
    issue_date: date
    valid_until: date
    currency: str = Field(default="INR", max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: List[ProformaItemCreate] = Field(..., min_length=1)


class UpdateProformaRequest(BaseModel):
    client_id: Optional[UUID] = None
    issue_date: Optional[date] = None
    valid_until: Optional[date] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: Optional[List[ProformaItemCreate]] = None


class ProformaItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class ProformaResponse(BaseModel):
    id: UUID
    proforma_number: str
    client_id: Optional[UUID] = None
    client_name: Optional[str] = None
    status: str
    issue_date: date
    valid_until: date
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    notes: Optional[str] = None
    terms: Optional[str] = None
    converted_to_invoice_id: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProformaDetailResponse(ProformaResponse):
    items: List[ProformaItemResponse] = []


class ProformaListResponse(BaseModel):
    items: List[ProformaResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_proforma_or_404(
    db: AsyncSession, proforma_id: UUID, company_id: UUID
) -> ProformaInvoice:
    result = await db.execute(
        select(ProformaInvoice).where(
            ProformaInvoice.id == proforma_id,
            ProformaInvoice.company_id == company_id,
            ProformaInvoice.is_deleted == False,
        )
    )
    proforma = result.unique().scalar_one_or_none()
    if proforma is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proforma invoice not found.")
    return proforma


async def _create_items(
    db: AsyncSession,
    proforma: ProformaInvoice,
    items: List[ProformaItemCreate],
) -> None:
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

        line_item = ProformaItem(
            proforma_id=proforma.id,
            product_id=item_data.product_id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            tax_rate=item_data.tax_rate,
            discount_percent=item_data.discount_percent,
            line_total=line_total,
        )
        db.add(line_item)

    proforma.subtotal = subtotal
    proforma.tax_amount = tax_total
    proforma.discount_amount = discount_total
    proforma.total_amount = subtotal + tax_total


async def _build_proforma_detail(db: AsyncSession, proforma: ProformaInvoice) -> ProformaDetailResponse:
    items_result = await db.execute(
        select(ProformaItem).where(ProformaItem.proforma_id == proforma.id)
    )
    items = [ProformaItemResponse.model_validate(i) for i in items_result.scalars().all()]

    client_name = None
    if proforma.client_id:
        client_result = await db.execute(
            select(Client.name).where(Client.id == proforma.client_id)
        )
        client_name = client_result.scalar_one_or_none()

    data = ProformaResponse.model_validate(proforma).model_dump()
    data["client_name"] = client_name
    data["items"] = items
    return ProformaDetailResponse(**data)


async def _get_next_proforma_number(db: AsyncSession, company_id: UUID) -> str:
    result = await db.execute(
        select(func.count(ProformaInvoice.id)).where(ProformaInvoice.company_id == company_id)
    )
    count = result.scalar() or 0
    return f"PF-{count + 1:05d}"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=ProformaListResponse,
    summary="List proforma invoices with filters and pagination",
)
async def list_proformas(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProformaListResponse:
    company_id = current_user.company_id
    filters = [ProformaInvoice.company_id == company_id, ProformaInvoice.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        filters.append(ProformaInvoice.proforma_number.ilike(pattern))
    if status_filter:
        filters.append(ProformaInvoice.status == status_filter)
    if client_id:
        filters.append(ProformaInvoice.client_id == client_id)
    if date_from:
        filters.append(ProformaInvoice.issue_date >= date_from)
    if date_to:
        filters.append(ProformaInvoice.issue_date <= date_to)

    count_result = await db.execute(
        select(func.count(ProformaInvoice.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(ProformaInvoice)
        .where(*filters)
        .order_by(ProformaInvoice.issue_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    proformas = result.unique().scalars().all()

    p_client_ids = list({p.client_id for p in proformas if p.client_id})
    client_names: dict = {}
    if p_client_ids:
        cn_result = await db.execute(
            select(Client.id, Client.name).where(Client.id.in_(p_client_ids))
        )
        client_names = {r.id: r.name for r in cn_result.all()}

    items: List[ProformaResponse] = []
    for p in proformas:
        data = ProformaResponse.model_validate(p).model_dump()
        data["client_name"] = client_names.get(p.client_id)
        items.append(ProformaResponse(**data))

    return ProformaListResponse(
        items=items, total=total, page=page, page_size=page_size
    )


@router.post(
    "",
    response_model=ProformaDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new proforma invoice",
)
async def create_proforma(
    payload: CreateProformaRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProformaDetailResponse:
    client_result = await db.execute(
        select(Client).where(
            Client.id == payload.client_id,
            Client.company_id == current_user.company_id,
            Client.is_deleted == False,
        )
    )
    if client_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    if payload.valid_until < payload.issue_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Valid until date must be on or after the issue date.",
        )

    proforma_number = await _get_next_proforma_number(db, current_user.company_id)

    proforma = ProformaInvoice(
        proforma_number=proforma_number,
        company_id=current_user.company_id,
        client_id=payload.client_id,
        status="draft",
        issue_date=payload.issue_date,
        valid_until=payload.valid_until,
        currency=payload.currency,
        notes=payload.notes,
        terms=payload.terms,
        subtotal=Decimal("0"),
        tax_amount=Decimal("0"),
        discount_amount=Decimal("0"),
        total_amount=Decimal("0"),
        created_by=current_user.id,
    )
    db.add(proforma)
    await db.flush()

    await _create_items(db, proforma, payload.items)

    await db.commit()
    await db.refresh(proforma)
    return await _build_proforma_detail(db, proforma)


@router.get(
    "/{proforma_id}",
    response_model=ProformaDetailResponse,
    summary="Get proforma invoice detail with items",
)
async def get_proforma(
    proforma_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProformaDetailResponse:
    proforma = await _get_proforma_or_404(db, proforma_id, current_user.company_id)
    return await _build_proforma_detail(db, proforma)


@router.put(
    "/{proforma_id}",
    response_model=ProformaDetailResponse,
    summary="Update a proforma invoice and its items",
)
async def update_proforma(
    proforma_id: UUID,
    payload: UpdateProformaRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProformaDetailResponse:
    proforma = await _get_proforma_or_404(db, proforma_id, current_user.company_id)

    if proforma.status in ("converted",):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Converted proforma invoices cannot be modified.",
        )

    if payload.items is not None and proforma.status not in ("draft",):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Line items can only be modified on draft proforma invoices.",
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
        setattr(proforma, field, value)

    issue = payload.issue_date or proforma.issue_date
    valid = payload.valid_until or proforma.valid_until
    if valid < issue:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Valid until date must be on or after the issue date.",
        )

    if payload.items is not None:
        existing_items_result = await db.execute(
            select(ProformaItem).where(ProformaItem.proforma_id == proforma.id)
        )
        for item in existing_items_result.scalars().all():
            await db.delete(item)
        await db.flush()

        await _create_items(db, proforma, payload.items)

    await db.commit()
    await db.refresh(proforma)
    return await _build_proforma_detail(db, proforma)


@router.delete(
    "/{proforma_id}",
    response_model=MessageResponse,
    summary="Soft-delete a proforma invoice",
)
async def delete_proforma(
    proforma_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    proforma = await _get_proforma_or_404(db, proforma_id, current_user.company_id)

    if proforma.status == "converted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Converted proforma invoices cannot be deleted.",
        )

    proforma.is_deleted = True
    await db.commit()
    return MessageResponse(message="Proforma invoice deleted successfully.")


@router.post(
    "/{proforma_id}/convert-to-invoice",
    response_model=ProformaDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Convert proforma invoice to invoice",
)
async def convert_to_invoice(
    proforma_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProformaDetailResponse:
    proforma = await _get_proforma_or_404(db, proforma_id, current_user.company_id)

    if proforma.status == "converted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Proforma invoice has already been converted to an invoice.",
        )

    invoice_number = await InvoiceService.get_next_number(db, current_user.company_id)
    today = date.today()

    invoice = Invoice(
        invoice_number=invoice_number,
        company_id=current_user.company_id,
        client_id=proforma.client_id,
        status="draft",
        issue_date=today,
        due_date=today,
        currency=proforma.currency,
        notes=proforma.notes,
        terms=proforma.terms,
        subtotal=proforma.subtotal,
        tax_amount=proforma.tax_amount,
        discount_amount=proforma.discount_amount,
        total_amount=proforma.total_amount,
        balance_due=proforma.total_amount,
        created_by=current_user.id,
    )
    db.add(invoice)
    await db.flush()

    # Copy proforma items to invoice items
    items_result = await db.execute(
        select(ProformaItem).where(ProformaItem.proforma_id == proforma.id)
    )
    for item in items_result.scalars().all():
        invoice_item = InvoiceItem(
            invoice_id=invoice.id,
            product_id=item.product_id,
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
            tax_rate=item.tax_rate,
            discount_percent=item.discount_percent,
            line_total=item.line_total,
        )
        db.add(invoice_item)

    proforma.status = "converted"
    proforma.converted_to_invoice_id = invoice.id

    await db.commit()
    await db.refresh(proforma)
    return await _build_proforma_detail(db, proforma)
