"""
Quotation routes: full CRUD, convert-to-invoice.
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
from app.models.quotation import Quotation
from app.models.quotation_item import QuotationItem
from app.models.user import User
from app.services.invoices.invoice_service import InvoiceService

router = APIRouter(prefix="/quotations", tags=["Quotations"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class QuotationItemCreate(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)


class CreateQuotationRequest(BaseModel):
    client_id: UUID
    issue_date: date
    valid_until: date
    currency: str = Field(default="INR", max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: List[QuotationItemCreate] = Field(..., min_length=1)


class UpdateQuotationRequest(BaseModel):
    client_id: Optional[UUID] = None
    issue_date: Optional[date] = None
    valid_until: Optional[date] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: Optional[List[QuotationItemCreate]] = None


class QuotationItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class QuotationResponse(BaseModel):
    id: UUID
    quotation_number: str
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


class QuotationDetailResponse(QuotationResponse):
    items: List[QuotationItemResponse] = []


class QuotationListResponse(BaseModel):
    items: List[QuotationResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_quotation_or_404(
    db: AsyncSession, quotation_id: UUID, company_id: UUID
) -> Quotation:
    result = await db.execute(
        select(Quotation).where(
            Quotation.id == quotation_id,
            Quotation.company_id == company_id,
            Quotation.is_deleted == False,
        )
    )
    quotation = result.unique().scalar_one_or_none()
    if quotation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return quotation


def _calculate_line_total(item: QuotationItemCreate) -> Decimal:
    base = item.quantity * item.unit_price
    discount = base * item.discount_percent / Decimal("100")
    after_discount = base - discount
    tax = after_discount * item.tax_rate / Decimal("100")
    return (after_discount + tax).quantize(Decimal("0.01"))


async def _create_items(
    db: AsyncSession,
    quotation: Quotation,
    items: List[QuotationItemCreate],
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

        line_item = QuotationItem(
            quotation_id=quotation.id,
            product_id=item_data.product_id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            tax_rate=item_data.tax_rate,
            discount_percent=item_data.discount_percent,
            line_total=line_total,
        )
        db.add(line_item)

    quotation.subtotal = subtotal
    quotation.tax_amount = tax_total
    quotation.discount_amount = discount_total
    quotation.total_amount = subtotal + tax_total


async def _build_quotation_detail(db: AsyncSession, quotation: Quotation) -> QuotationDetailResponse:
    items_result = await db.execute(
        select(QuotationItem).where(QuotationItem.quotation_id == quotation.id)
    )
    items = [QuotationItemResponse.model_validate(i) for i in items_result.scalars().all()]

    client_name = None
    if quotation.client_id:
        client_result = await db.execute(
            select(Client.name).where(Client.id == quotation.client_id)
        )
        client_name = client_result.scalar_one_or_none()

    data = QuotationResponse.model_validate(quotation).model_dump()
    data["client_name"] = client_name
    data["items"] = items
    return QuotationDetailResponse(**data)


async def _get_next_quotation_number(db: AsyncSession, company_id: UUID) -> str:
    result = await db.execute(
        select(func.count(Quotation.id)).where(Quotation.company_id == company_id)
    )
    count = result.scalar() or 0
    return f"QTN-{count + 1:05d}"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=QuotationListResponse,
    summary="List quotations with filters and pagination",
)
async def list_quotations(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QuotationListResponse:
    company_id = current_user.company_id
    filters = [Quotation.company_id == company_id, Quotation.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        filters.append(Quotation.quotation_number.ilike(pattern))
    if status_filter:
        filters.append(Quotation.status == status_filter)
    if client_id:
        filters.append(Quotation.client_id == client_id)
    if date_from:
        filters.append(Quotation.issue_date >= date_from)
    if date_to:
        filters.append(Quotation.issue_date <= date_to)

    count_result = await db.execute(
        select(func.count(Quotation.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Quotation)
        .where(*filters)
        .order_by(Quotation.issue_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    quotations = result.unique().scalars().all()

    q_client_ids = list({q.client_id for q in quotations if q.client_id})
    client_names: dict = {}
    if q_client_ids:
        cn_result = await db.execute(
            select(Client.id, Client.name).where(Client.id.in_(q_client_ids))
        )
        client_names = {r.id: r.name for r in cn_result.all()}

    items: List[QuotationResponse] = []
    for q in quotations:
        data = QuotationResponse.model_validate(q).model_dump()
        data["client_name"] = client_names.get(q.client_id)
        items.append(QuotationResponse(**data))

    return QuotationListResponse(
        items=items, total=total, page=page, page_size=page_size
    )


@router.post(
    "",
    response_model=QuotationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new quotation",
)
async def create_quotation(
    payload: CreateQuotationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QuotationDetailResponse:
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

    quotation_number = await _get_next_quotation_number(db, current_user.company_id)

    quotation = Quotation(
        quotation_number=quotation_number,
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
    db.add(quotation)
    await db.flush()

    await _create_items(db, quotation, payload.items)

    await db.commit()
    await db.refresh(quotation)
    return await _build_quotation_detail(db, quotation)


@router.get(
    "/{quotation_id}",
    response_model=QuotationDetailResponse,
    summary="Get quotation detail with items",
)
async def get_quotation(
    quotation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QuotationDetailResponse:
    quotation = await _get_quotation_or_404(db, quotation_id, current_user.company_id)
    return await _build_quotation_detail(db, quotation)


@router.put(
    "/{quotation_id}",
    response_model=QuotationDetailResponse,
    summary="Update a quotation and its items",
)
async def update_quotation(
    quotation_id: UUID,
    payload: UpdateQuotationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QuotationDetailResponse:
    quotation = await _get_quotation_or_404(db, quotation_id, current_user.company_id)

    if quotation.status in ("converted",):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Converted quotations cannot be modified.",
        )

    if payload.items is not None and quotation.status not in ("draft",):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Line items can only be modified on draft quotations.",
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
        setattr(quotation, field, value)

    issue = payload.issue_date or quotation.issue_date
    valid = payload.valid_until or quotation.valid_until
    if valid < issue:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Valid until date must be on or after the issue date.",
        )

    if payload.items is not None:
        existing_items_result = await db.execute(
            select(QuotationItem).where(QuotationItem.quotation_id == quotation.id)
        )
        for item in existing_items_result.scalars().all():
            await db.delete(item)
        await db.flush()

        await _create_items(db, quotation, payload.items)

    await db.commit()
    await db.refresh(quotation)
    return await _build_quotation_detail(db, quotation)


@router.delete(
    "/{quotation_id}",
    response_model=MessageResponse,
    summary="Soft-delete a quotation",
)
async def delete_quotation(
    quotation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    quotation = await _get_quotation_or_404(db, quotation_id, current_user.company_id)

    if quotation.status == "converted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Converted quotations cannot be deleted.",
        )

    quotation.is_deleted = True
    await db.commit()
    return MessageResponse(message="Quotation deleted successfully.")


@router.post(
    "/{quotation_id}/convert-to-invoice",
    response_model=QuotationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Convert quotation to invoice",
)
async def convert_to_invoice(
    quotation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QuotationDetailResponse:
    quotation = await _get_quotation_or_404(db, quotation_id, current_user.company_id)

    if quotation.status == "converted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quotation has already been converted to an invoice.",
        )

    invoice_number = await InvoiceService.get_next_number(db, current_user.company_id)
    today = date.today()

    invoice = Invoice(
        invoice_number=invoice_number,
        company_id=current_user.company_id,
        client_id=quotation.client_id,
        status="draft",
        issue_date=today,
        due_date=today,
        currency=quotation.currency,
        notes=quotation.notes,
        terms=quotation.terms,
        subtotal=quotation.subtotal,
        tax_amount=quotation.tax_amount,
        discount_amount=quotation.discount_amount,
        total_amount=quotation.total_amount,
        balance_due=quotation.total_amount,
        created_by=current_user.id,
    )
    db.add(invoice)
    await db.flush()

    # Copy quotation items to invoice items
    items_result = await db.execute(
        select(QuotationItem).where(QuotationItem.quotation_id == quotation.id)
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

    quotation.status = "converted"
    quotation.converted_to_invoice_id = invoice.id

    await db.commit()
    await db.refresh(quotation)
    return await _build_quotation_detail(db, quotation)
