"""
Purchase Order CRUD routes with search, filtering, pagination, and line items.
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
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem
from app.models.user import User

router = APIRouter(prefix="/purchase-orders", tags=["Purchase Orders"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class PurchaseOrderItemBase(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1)
    quantity: Decimal = Field(default=Decimal("1"), ge=0)
    unit_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)


class PurchaseOrderItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class CreatePurchaseOrderRequest(BaseModel):
    vendor_name: str = Field(..., min_length=1, max_length=200)
    vendor_email: Optional[str] = Field(None, max_length=255)
    vendor_phone: Optional[str] = Field(None, max_length=20)
    vendor_gstin: Optional[str] = Field(None, max_length=20)
    status: str = Field(default="draft")
    issue_date: date
    expected_date: Optional[date] = None
    currency: str = Field(default="INR", max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    shipping_address: Optional[str] = None
    items: List[PurchaseOrderItemBase] = Field(default_factory=list)


class UpdatePurchaseOrderRequest(BaseModel):
    vendor_name: Optional[str] = Field(None, min_length=1, max_length=200)
    vendor_email: Optional[str] = Field(None, max_length=255)
    vendor_phone: Optional[str] = Field(None, max_length=20)
    vendor_gstin: Optional[str] = Field(None, max_length=20)
    status: Optional[str] = None
    issue_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = None
    terms: Optional[str] = None
    shipping_address: Optional[str] = None
    items: Optional[List[PurchaseOrderItemBase]] = None


class PurchaseOrderResponse(BaseModel):
    id: UUID
    po_number: str
    vendor_name: str
    vendor_email: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_gstin: Optional[str] = None
    status: str
    issue_date: date
    expected_date: Optional[date] = None
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    notes: Optional[str] = None
    terms: Optional[str] = None
    shipping_address: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class PurchaseOrderDetailResponse(PurchaseOrderResponse):
    items: List[PurchaseOrderItemResponse] = []


class PurchaseOrderListResponse(BaseModel):
    items: List[PurchaseOrderResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_po_or_404(
    db: AsyncSession, po_id: UUID, company_id: UUID
) -> PurchaseOrder:
    result = await db.execute(
        select(PurchaseOrder).where(
            PurchaseOrder.id == po_id,
            PurchaseOrder.company_id == company_id,
            PurchaseOrder.is_deleted == False,
        )
    )
    po = result.scalar_one_or_none()
    if po is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found.",
        )
    return po


async def _generate_po_number(db: AsyncSession, company_id: UUID) -> str:
    result = await db.execute(
        select(func.count(PurchaseOrder.id)).where(
            PurchaseOrder.company_id == company_id,
        )
    )
    count = result.scalar() or 0
    return f"PO-{count + 1:05d}"


def _calculate_item(item_data: PurchaseOrderItemBase) -> dict:
    qty = item_data.quantity
    price = item_data.unit_price
    discount = item_data.discount_percent
    tax = item_data.tax_rate

    base = qty * price
    discount_amt = base * discount / Decimal("100")
    after_discount = base - discount_amt
    tax_amt = after_discount * tax / Decimal("100")
    line_total = after_discount + tax_amt

    return {
        "line_total": line_total,
        "subtotal_contribution": after_discount,
        "tax_contribution": tax_amt,
        "discount_contribution": discount_amt,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=PurchaseOrderListResponse,
    summary="List purchase orders with search, filter, and pagination",
)
async def list_purchase_orders(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderListResponse:
    company_id = current_user.company_id
    base_filter = [
        PurchaseOrder.company_id == company_id,
        PurchaseOrder.is_deleted == False,
    ]

    if search:
        pattern = f"%{search}%"
        base_filter.append(
            or_(
                PurchaseOrder.vendor_name.ilike(pattern),
                PurchaseOrder.po_number.ilike(pattern),
                PurchaseOrder.vendor_email.ilike(pattern),
            )
        )
    if status_filter:
        base_filter.append(PurchaseOrder.status == status_filter)

    count_result = await db.execute(
        select(func.count(PurchaseOrder.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(PurchaseOrder)
        .where(*base_filter)
        .order_by(PurchaseOrder.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    orders = result.unique().scalars().all()

    return PurchaseOrderListResponse(
        items=[PurchaseOrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=PurchaseOrderDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new purchase order",
)
async def create_purchase_order(
    payload: CreatePurchaseOrderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderDetailResponse:
    po_number = await _generate_po_number(db, current_user.company_id)

    subtotal = Decimal("0")
    tax_amount = Decimal("0")
    discount_amount = Decimal("0")

    po_items = []
    for item_data in payload.items:
        calc = _calculate_item(item_data)
        subtotal += calc["subtotal_contribution"]
        tax_amount += calc["tax_contribution"]
        discount_amount += calc["discount_contribution"]
        po_items.append(
            PurchaseOrderItem(
                **item_data.model_dump(),
                line_total=calc["line_total"],
            )
        )

    total_amount = subtotal + tax_amount

    po = PurchaseOrder(
        company_id=current_user.company_id,
        created_by=current_user.id,
        po_number=po_number,
        vendor_name=payload.vendor_name,
        vendor_email=payload.vendor_email,
        vendor_phone=payload.vendor_phone,
        vendor_gstin=payload.vendor_gstin,
        status=payload.status,
        issue_date=payload.issue_date,
        expected_date=payload.expected_date,
        currency=payload.currency,
        notes=payload.notes,
        terms=payload.terms,
        shipping_address=payload.shipping_address,
        subtotal=subtotal,
        tax_amount=tax_amount,
        discount_amount=discount_amount,
        total_amount=total_amount,
        items=po_items,
    )

    db.add(po)
    await db.commit()
    await db.refresh(po)

    return PurchaseOrderDetailResponse.model_validate(po)


@router.get(
    "/{po_id}",
    response_model=PurchaseOrderDetailResponse,
    summary="Get purchase order detail with items",
)
async def get_purchase_order(
    po_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderDetailResponse:
    po = await _get_po_or_404(db, po_id, current_user.company_id)
    return PurchaseOrderDetailResponse.model_validate(po)


@router.put(
    "/{po_id}",
    response_model=PurchaseOrderDetailResponse,
    summary="Update a purchase order",
)
async def update_purchase_order(
    po_id: UUID,
    payload: UpdatePurchaseOrderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderDetailResponse:
    po = await _get_po_or_404(db, po_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    # Handle items replacement if provided
    items_data = update_data.pop("items", None)
    if items_data is not None:
        # Remove existing items
        for existing_item in list(po.items):
            await db.delete(existing_item)

        subtotal = Decimal("0")
        tax_amount = Decimal("0")
        discount_amount = Decimal("0")

        new_items = []
        for item_dict in items_data:
            item_data = PurchaseOrderItemBase(**item_dict)
            calc = _calculate_item(item_data)
            subtotal += calc["subtotal_contribution"]
            tax_amount += calc["tax_contribution"]
            discount_amount += calc["discount_contribution"]
            new_items.append(
                PurchaseOrderItem(
                    purchase_order_id=po.id,
                    **item_data.model_dump(),
                    line_total=calc["line_total"],
                )
            )

        po.subtotal = subtotal
        po.tax_amount = tax_amount
        po.discount_amount = discount_amount
        po.total_amount = subtotal + tax_amount
        po.items = new_items

    for field, value in update_data.items():
        setattr(po, field, value)

    await db.commit()
    await db.refresh(po)
    return PurchaseOrderDetailResponse.model_validate(po)


@router.delete(
    "/{po_id}",
    response_model=MessageResponse,
    summary="Soft-delete a purchase order",
)
async def delete_purchase_order(
    po_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    po = await _get_po_or_404(db, po_id, current_user.company_id)
    po.is_deleted = True
    await db.commit()
    return MessageResponse(message="Purchase order deleted successfully.")
