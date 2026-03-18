"""
Delivery Challan CRUD routes with search, filtering, pagination, and line items.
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
from app.models.delivery_challan import DeliveryChallan
from app.models.delivery_challan_item import DeliveryChallanItem
from app.models.user import User

router = APIRouter(prefix="/delivery-challans", tags=["Delivery Challans"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class DeliveryChallanItemBase(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1)
    quantity: Decimal = Field(default=Decimal("1"), ge=0)
    unit: Optional[str] = Field(None, max_length=20)


class DeliveryChallanItemResponse(BaseModel):
    id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit: Optional[str] = None

    model_config = {"from_attributes": True}


class CreateDeliveryChallanRequest(BaseModel):
    client_id: Optional[UUID] = None
    invoice_id: Optional[UUID] = None
    status: str = Field(default="draft")
    dispatch_date: date
    delivery_date: Optional[date] = None
    transport_mode: Optional[str] = Field(None, max_length=50)
    vehicle_number: Optional[str] = Field(None, max_length=50)
    tracking_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    items: List[DeliveryChallanItemBase] = Field(default_factory=list)


class UpdateDeliveryChallanRequest(BaseModel):
    client_id: Optional[UUID] = None
    invoice_id: Optional[UUID] = None
    status: Optional[str] = None
    dispatch_date: Optional[date] = None
    delivery_date: Optional[date] = None
    transport_mode: Optional[str] = Field(None, max_length=50)
    vehicle_number: Optional[str] = Field(None, max_length=50)
    tracking_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    items: Optional[List[DeliveryChallanItemBase]] = None


class DeliveryChallanResponse(BaseModel):
    id: UUID
    challan_number: str
    client_id: Optional[UUID] = None
    invoice_id: Optional[UUID] = None
    status: str
    dispatch_date: date
    delivery_date: Optional[date] = None
    transport_mode: Optional[str] = None
    vehicle_number: Optional[str] = None
    tracking_number: Optional[str] = None
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DeliveryChallanDetailResponse(DeliveryChallanResponse):
    items: List[DeliveryChallanItemResponse] = []


class DeliveryChallanListResponse(BaseModel):
    items: List[DeliveryChallanResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_challan_or_404(
    db: AsyncSession, challan_id: UUID, company_id: UUID
) -> DeliveryChallan:
    result = await db.execute(
        select(DeliveryChallan).where(
            DeliveryChallan.id == challan_id,
            DeliveryChallan.company_id == company_id,
            DeliveryChallan.is_deleted == False,
        )
    )
    challan = result.scalar_one_or_none()
    if challan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Delivery challan not found.",
        )
    return challan


async def _generate_challan_number(db: AsyncSession, company_id: UUID) -> str:
    result = await db.execute(
        select(func.count(DeliveryChallan.id)).where(
            DeliveryChallan.company_id == company_id,
        )
    )
    count = result.scalar() or 0
    return f"DC-{count + 1:05d}"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=DeliveryChallanListResponse,
    summary="List delivery challans with search, filter, and pagination",
)
async def list_delivery_challans(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeliveryChallanListResponse:
    company_id = current_user.company_id
    base_filter = [
        DeliveryChallan.company_id == company_id,
        DeliveryChallan.is_deleted == False,
    ]

    if search:
        pattern = f"%{search}%"
        base_filter.append(
            or_(
                DeliveryChallan.challan_number.ilike(pattern),
                DeliveryChallan.tracking_number.ilike(pattern),
                DeliveryChallan.vehicle_number.ilike(pattern),
            )
        )
    if status_filter:
        base_filter.append(DeliveryChallan.status == status_filter)
    if client_id:
        base_filter.append(DeliveryChallan.client_id == client_id)

    count_result = await db.execute(
        select(func.count(DeliveryChallan.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(DeliveryChallan)
        .where(*base_filter)
        .order_by(DeliveryChallan.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    challans = result.unique().scalars().all()

    return DeliveryChallanListResponse(
        items=[DeliveryChallanResponse.model_validate(c) for c in challans],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=DeliveryChallanDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new delivery challan",
)
async def create_delivery_challan(
    payload: CreateDeliveryChallanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeliveryChallanDetailResponse:
    challan_number = await _generate_challan_number(db, current_user.company_id)

    challan_items = [
        DeliveryChallanItem(**item.model_dump())
        for item in payload.items
    ]

    challan = DeliveryChallan(
        company_id=current_user.company_id,
        created_by=current_user.id,
        challan_number=challan_number,
        client_id=payload.client_id,
        invoice_id=payload.invoice_id,
        status=payload.status,
        dispatch_date=payload.dispatch_date,
        delivery_date=payload.delivery_date,
        transport_mode=payload.transport_mode,
        vehicle_number=payload.vehicle_number,
        tracking_number=payload.tracking_number,
        notes=payload.notes,
        shipping_address=payload.shipping_address,
        items=challan_items,
    )

    db.add(challan)
    await db.commit()
    await db.refresh(challan)

    return DeliveryChallanDetailResponse.model_validate(challan)


@router.get(
    "/{challan_id}",
    response_model=DeliveryChallanDetailResponse,
    summary="Get delivery challan detail with items",
)
async def get_delivery_challan(
    challan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeliveryChallanDetailResponse:
    challan = await _get_challan_or_404(db, challan_id, current_user.company_id)
    return DeliveryChallanDetailResponse.model_validate(challan)


@router.put(
    "/{challan_id}",
    response_model=DeliveryChallanDetailResponse,
    summary="Update a delivery challan",
)
async def update_delivery_challan(
    challan_id: UUID,
    payload: UpdateDeliveryChallanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeliveryChallanDetailResponse:
    challan = await _get_challan_or_404(db, challan_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    # Handle items replacement if provided
    items_data = update_data.pop("items", None)
    if items_data is not None:
        for existing_item in list(challan.items):
            await db.delete(existing_item)

        challan.items = [
            DeliveryChallanItem(
                delivery_challan_id=challan.id,
                **DeliveryChallanItemBase(**item_dict).model_dump(),
            )
            for item_dict in items_data
        ]

    for field, value in update_data.items():
        setattr(challan, field, value)

    await db.commit()
    await db.refresh(challan)
    return DeliveryChallanDetailResponse.model_validate(challan)


@router.delete(
    "/{challan_id}",
    response_model=MessageResponse,
    summary="Soft-delete a delivery challan",
)
async def delete_delivery_challan(
    challan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    challan = await _get_challan_or_404(db, challan_id, current_user.company_id)
    challan.is_deleted = True
    await db.commit()
    return MessageResponse(message="Delivery challan deleted successfully.")
