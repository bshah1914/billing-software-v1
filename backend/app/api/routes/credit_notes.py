"""
Credit Note routes: full CRUD, apply to invoice.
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
from app.models.credit_note import CreditNote
from app.models.credit_note_item import CreditNoteItem
from app.models.invoice import Invoice
from app.models.user import User

router = APIRouter(prefix="/credit-notes", tags=["Credit Notes"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreditNoteItemCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100)


class CreateCreditNoteRequest(BaseModel):
    client_id: UUID
    invoice_id: Optional[UUID] = None
    issue_date: date
    currency: str = Field(default="INR", max_length=3)
    reason: Optional[str] = None
    notes: Optional[str] = None
    items: List[CreditNoteItemCreate] = Field(..., min_length=1)


class UpdateCreditNoteRequest(BaseModel):
    client_id: Optional[UUID] = None
    invoice_id: Optional[UUID] = None
    issue_date: Optional[date] = None
    currency: Optional[str] = Field(None, max_length=3)
    reason: Optional[str] = None
    notes: Optional[str] = None
    items: Optional[List[CreditNoteItemCreate]] = None


class CreditNoteItemResponse(BaseModel):
    id: UUID
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class CreditNoteResponse(BaseModel):
    id: UUID
    credit_note_number: str
    client_id: Optional[UUID] = None
    client_name: Optional[str] = None
    invoice_id: Optional[UUID] = None
    status: str
    issue_date: date
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CreditNoteDetailResponse(CreditNoteResponse):
    items: List[CreditNoteItemResponse] = []


class CreditNoteListResponse(BaseModel):
    items: List[CreditNoteResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_credit_note_or_404(
    db: AsyncSession, credit_note_id: UUID, company_id: UUID
) -> CreditNote:
    result = await db.execute(
        select(CreditNote).where(
            CreditNote.id == credit_note_id,
            CreditNote.company_id == company_id,
            CreditNote.is_deleted == False,
        )
    )
    cn = result.unique().scalar_one_or_none()
    if cn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credit note not found.")
    return cn


async def _create_items(
    db: AsyncSession,
    credit_note: CreditNote,
    items: List[CreditNoteItemCreate],
) -> None:
    subtotal = Decimal("0")
    tax_total = Decimal("0")

    for item_data in items:
        base = item_data.quantity * item_data.unit_price
        tax = base * item_data.tax_rate / Decimal("100")
        line_total = (base + tax).quantize(Decimal("0.01"))

        subtotal += base.quantize(Decimal("0.01"))
        tax_total += tax.quantize(Decimal("0.01"))

        line_item = CreditNoteItem(
            credit_note_id=credit_note.id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            tax_rate=item_data.tax_rate,
            line_total=line_total,
        )
        db.add(line_item)

    credit_note.subtotal = subtotal
    credit_note.tax_amount = tax_total
    credit_note.total_amount = subtotal + tax_total


async def _build_credit_note_detail(db: AsyncSession, cn: CreditNote) -> CreditNoteDetailResponse:
    items_result = await db.execute(
        select(CreditNoteItem).where(CreditNoteItem.credit_note_id == cn.id)
    )
    items = [CreditNoteItemResponse.model_validate(i) for i in items_result.scalars().all()]

    client_name = None
    if cn.client_id:
        client_result = await db.execute(
            select(Client.name).where(Client.id == cn.client_id)
        )
        client_name = client_result.scalar_one_or_none()

    data = CreditNoteResponse.model_validate(cn).model_dump()
    data["client_name"] = client_name
    data["items"] = items
    return CreditNoteDetailResponse(**data)


async def _get_next_credit_note_number(db: AsyncSession, company_id: UUID) -> str:
    result = await db.execute(
        select(func.count(CreditNote.id)).where(CreditNote.company_id == company_id)
    )
    count = result.scalar() or 0
    return f"CN-{count + 1:05d}"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=CreditNoteListResponse,
    summary="List credit notes with filters and pagination",
)
async def list_credit_notes(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    invoice_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditNoteListResponse:
    company_id = current_user.company_id
    filters = [CreditNote.company_id == company_id, CreditNote.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        filters.append(CreditNote.credit_note_number.ilike(pattern))
    if status_filter:
        filters.append(CreditNote.status == status_filter)
    if client_id:
        filters.append(CreditNote.client_id == client_id)
    if invoice_id:
        filters.append(CreditNote.invoice_id == invoice_id)
    if date_from:
        filters.append(CreditNote.issue_date >= date_from)
    if date_to:
        filters.append(CreditNote.issue_date <= date_to)

    count_result = await db.execute(
        select(func.count(CreditNote.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(CreditNote)
        .where(*filters)
        .order_by(CreditNote.issue_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    credit_notes = result.unique().scalars().all()

    cn_client_ids = list({cn.client_id for cn in credit_notes if cn.client_id})
    client_names: dict = {}
    if cn_client_ids:
        cn_result = await db.execute(
            select(Client.id, Client.name).where(Client.id.in_(cn_client_ids))
        )
        client_names = {r.id: r.name for r in cn_result.all()}

    items: List[CreditNoteResponse] = []
    for cn in credit_notes:
        data = CreditNoteResponse.model_validate(cn).model_dump()
        data["client_name"] = client_names.get(cn.client_id)
        items.append(CreditNoteResponse(**data))

    return CreditNoteListResponse(
        items=items, total=total, page=page, page_size=page_size
    )


@router.post(
    "",
    response_model=CreditNoteDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new credit note",
)
async def create_credit_note(
    payload: CreateCreditNoteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditNoteDetailResponse:
    # Validate client
    client_result = await db.execute(
        select(Client).where(
            Client.id == payload.client_id,
            Client.company_id == current_user.company_id,
            Client.is_deleted == False,
        )
    )
    if client_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found.")

    # Validate invoice if provided
    if payload.invoice_id:
        invoice_result = await db.execute(
            select(Invoice).where(
                Invoice.id == payload.invoice_id,
                Invoice.company_id == current_user.company_id,
                Invoice.is_deleted == False,
            )
        )
        if invoice_result.scalar_one_or_none() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

    credit_note_number = await _get_next_credit_note_number(db, current_user.company_id)

    credit_note = CreditNote(
        credit_note_number=credit_note_number,
        company_id=current_user.company_id,
        client_id=payload.client_id,
        invoice_id=payload.invoice_id,
        status="draft",
        issue_date=payload.issue_date,
        currency=payload.currency,
        reason=payload.reason,
        notes=payload.notes,
        subtotal=Decimal("0"),
        tax_amount=Decimal("0"),
        total_amount=Decimal("0"),
        created_by=current_user.id,
    )
    db.add(credit_note)
    await db.flush()

    await _create_items(db, credit_note, payload.items)

    await db.commit()
    await db.refresh(credit_note)
    return await _build_credit_note_detail(db, credit_note)


@router.get(
    "/{credit_note_id}",
    response_model=CreditNoteDetailResponse,
    summary="Get credit note detail with items",
)
async def get_credit_note(
    credit_note_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditNoteDetailResponse:
    cn = await _get_credit_note_or_404(db, credit_note_id, current_user.company_id)
    return await _build_credit_note_detail(db, cn)


@router.put(
    "/{credit_note_id}",
    response_model=CreditNoteDetailResponse,
    summary="Update a credit note and its items",
)
async def update_credit_note(
    credit_note_id: UUID,
    payload: UpdateCreditNoteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditNoteDetailResponse:
    cn = await _get_credit_note_or_404(db, credit_note_id, current_user.company_id)

    if cn.status in ("applied", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot modify a credit note with status '{cn.status}'.",
        )

    if payload.items is not None and cn.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Line items can only be modified on draft credit notes.",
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

    if payload.invoice_id:
        invoice_result = await db.execute(
            select(Invoice).where(
                Invoice.id == payload.invoice_id,
                Invoice.company_id == current_user.company_id,
                Invoice.is_deleted == False,
            )
        )
        if invoice_result.scalar_one_or_none() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

    for field, value in update_data.items():
        setattr(cn, field, value)

    if payload.items is not None:
        existing_items_result = await db.execute(
            select(CreditNoteItem).where(CreditNoteItem.credit_note_id == cn.id)
        )
        for item in existing_items_result.scalars().all():
            await db.delete(item)
        await db.flush()

        await _create_items(db, cn, payload.items)

    await db.commit()
    await db.refresh(cn)
    return await _build_credit_note_detail(db, cn)


@router.delete(
    "/{credit_note_id}",
    response_model=MessageResponse,
    summary="Soft-delete a credit note",
)
async def delete_credit_note(
    credit_note_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    cn = await _get_credit_note_or_404(db, credit_note_id, current_user.company_id)

    if cn.status == "applied":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Applied credit notes cannot be deleted.",
        )

    cn.is_deleted = True
    await db.commit()
    return MessageResponse(message="Credit note deleted successfully.")


@router.post(
    "/{credit_note_id}/apply",
    response_model=CreditNoteDetailResponse,
    summary="Apply credit note to the linked invoice",
)
async def apply_credit_note(
    credit_note_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditNoteDetailResponse:
    cn = await _get_credit_note_or_404(db, credit_note_id, current_user.company_id)

    if cn.status == "applied":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit note has already been applied.",
        )

    if cn.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cancelled credit notes cannot be applied.",
        )

    if not cn.invoice_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit note is not linked to an invoice.",
        )

    # Fetch the linked invoice
    invoice_result = await db.execute(
        select(Invoice).where(
            Invoice.id == cn.invoice_id,
            Invoice.company_id == current_user.company_id,
            Invoice.is_deleted == False,
        )
    )
    invoice = invoice_result.scalar_one_or_none()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked invoice not found.")

    # Adjust the invoice balance_due
    credit_amount = cn.total_amount
    invoice.balance_due = max(Decimal("0"), invoice.balance_due - credit_amount)

    if invoice.balance_due <= 0:
        invoice.balance_due = Decimal("0")
        invoice.status = "paid"
    elif invoice.balance_due < invoice.total_amount:
        invoice.status = "partially_paid"

    cn.status = "applied"

    await db.commit()
    await db.refresh(cn)
    return await _build_credit_note_detail(db, cn)
