"""
Inventory management routes: stock levels, adjustments, low-stock alerts, and transaction history.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.product import Product
from app.models.user import User

router = APIRouter(prefix="/inventory", tags=["Inventory"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class InventoryResponse(BaseModel):
    id: UUID
    company_id: UUID
    product_id: UUID
    product_name: Optional[str] = None
    current_stock: Decimal
    low_stock_threshold: Decimal
    unit: str
    warehouse_location: Optional[str] = None
    last_restocked_at: Optional[datetime] = None
    is_low_stock: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InventoryListResponse(BaseModel):
    items: List[InventoryResponse]
    total: int
    page: int
    page_size: int


class AdjustStockRequest(BaseModel):
    inventory_id: UUID
    quantity: Decimal = Field(..., description="Positive to add, negative to subtract")
    type: str = Field(..., pattern=r"^(purchase|sale|adjustment|return)$")
    reference_type: Optional[str] = Field(None, pattern=r"^(invoice|purchase_order|manual)$")
    reference_id: Optional[UUID] = None
    notes: Optional[str] = None


class TransactionResponse(BaseModel):
    id: UUID
    inventory_id: UUID
    type: str
    quantity: Decimal
    reference_type: Optional[str] = None
    reference_id: Optional[UUID] = None
    notes: Optional[str] = None
    created_by: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionListResponse(BaseModel):
    items: List[TransactionResponse]
    total: int
    page: int
    page_size: int


class InventoryDetailResponse(InventoryResponse):
    recent_transactions: List[TransactionResponse] = []


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_inventory_or_404(
    db: AsyncSession, inventory_id: UUID, company_id: UUID
) -> Inventory:
    result = await db.execute(
        select(Inventory).where(
            Inventory.id == inventory_id,
            Inventory.company_id == company_id,
            Inventory.is_deleted == False,
        )
    )
    inventory = result.scalar_one_or_none()
    if inventory is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")
    return inventory


def _build_inventory_response(inv: Inventory, product_name: Optional[str] = None) -> InventoryResponse:
    data = InventoryResponse.model_validate(inv).model_dump()
    data["product_name"] = product_name
    data["is_low_stock"] = inv.current_stock < inv.low_stock_threshold
    return InventoryResponse(**data)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=InventoryListResponse,
    summary="List inventory with stock levels and low stock alerts",
)
async def list_inventory(
    search: Optional[str] = Query(None, max_length=200),
    warehouse: Optional[str] = Query(None),
    low_stock_only: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InventoryListResponse:
    company_id = current_user.company_id
    base_filter = [Inventory.company_id == company_id, Inventory.is_deleted == False]

    if warehouse:
        base_filter.append(Inventory.warehouse_location == warehouse)
    if low_stock_only:
        base_filter.append(Inventory.current_stock < Inventory.low_stock_threshold)

    # Join with Product for search
    query = select(Inventory, Product.name.label("product_name")).join(
        Product, Inventory.product_id == Product.id, isouter=True
    ).where(*base_filter)

    if search:
        pattern = f"%{search}%"
        query = query.where(Product.name.ilike(pattern))

    # Count
    count_q = select(func.count()).select_from(
        select(Inventory.id).join(
            Product, Inventory.product_id == Product.id, isouter=True
        ).where(*base_filter).subquery()
    )
    if search:
        count_q = select(func.count()).select_from(
            select(Inventory.id).join(
                Product, Inventory.product_id == Product.id, isouter=True
            ).where(*base_filter).where(Product.name.ilike(f"%{search}%")).subquery()
        )
    count_result = await db.execute(count_q)
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Inventory.created_at.desc()).offset(offset).limit(page_size)
    )
    rows = result.all()

    items = []
    for inv, product_name in rows:
        items.append(_build_inventory_response(inv, product_name))

    return InventoryListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/low-stock",
    response_model=InventoryListResponse,
    summary="List items below low stock threshold",
)
async def low_stock(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InventoryListResponse:
    company_id = current_user.company_id
    base_filter = [
        Inventory.company_id == company_id,
        Inventory.is_deleted == False,
        Inventory.current_stock < Inventory.low_stock_threshold,
    ]

    count_result = await db.execute(
        select(func.count(Inventory.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Inventory, Product.name.label("product_name"))
        .join(Product, Inventory.product_id == Product.id, isouter=True)
        .where(*base_filter)
        .order_by(Inventory.current_stock.asc())
        .offset(offset)
        .limit(page_size)
    )
    rows = result.all()

    items = [_build_inventory_response(inv, product_name) for inv, product_name in rows]
    return InventoryListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/transactions",
    response_model=TransactionListResponse,
    summary="List all inventory transactions with filters",
)
async def list_transactions(
    inventory_id: Optional[UUID] = Query(None),
    type: Optional[str] = Query(None),
    reference_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionListResponse:
    company_id = current_user.company_id
    base_filter = [InventoryTransaction.company_id == company_id]

    if inventory_id:
        base_filter.append(InventoryTransaction.inventory_id == inventory_id)
    if type:
        base_filter.append(InventoryTransaction.type == type)
    if reference_type:
        base_filter.append(InventoryTransaction.reference_type == reference_type)

    count_result = await db.execute(
        select(func.count(InventoryTransaction.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(InventoryTransaction)
        .where(*base_filter)
        .order_by(InventoryTransaction.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    transactions = result.scalars().all()

    return TransactionListResponse(
        items=[TransactionResponse.model_validate(t) for t in transactions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{inventory_id}",
    response_model=InventoryDetailResponse,
    summary="Get inventory detail with recent transactions",
)
async def get_inventory(
    inventory_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InventoryDetailResponse:
    inv = await _get_inventory_or_404(db, inventory_id, current_user.company_id)

    # Get product name
    product_result = await db.execute(
        select(Product.name).where(Product.id == inv.product_id)
    )
    product_name = product_result.scalar_one_or_none()

    # Get recent transactions
    txn_result = await db.execute(
        select(InventoryTransaction)
        .where(InventoryTransaction.inventory_id == inventory_id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(20)
    )
    transactions = [TransactionResponse.model_validate(t) for t in txn_result.scalars().all()]

    data = _build_inventory_response(inv, product_name).model_dump()
    data["recent_transactions"] = transactions
    return InventoryDetailResponse(**data)


@router.post(
    "/adjust",
    response_model=InventoryDetailResponse,
    summary="Adjust stock manually",
)
async def adjust_stock(
    payload: AdjustStockRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InventoryDetailResponse:
    """Adjust stock level and create a transaction record."""
    inv = await _get_inventory_or_404(db, payload.inventory_id, current_user.company_id)

    new_stock = inv.current_stock + payload.quantity
    if new_stock < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Current: {inv.current_stock}, adjustment: {payload.quantity}.",
        )

    inv.current_stock = new_stock
    if payload.type == "purchase":
        inv.last_restocked_at = datetime.now(timezone.utc)

    transaction = InventoryTransaction(
        company_id=current_user.company_id,
        inventory_id=inv.id,
        type=payload.type,
        quantity=payload.quantity,
        reference_type=payload.reference_type,
        reference_id=payload.reference_id,
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(transaction)

    await db.commit()
    await db.refresh(inv)

    # Build response
    product_result = await db.execute(
        select(Product.name).where(Product.id == inv.product_id)
    )
    product_name = product_result.scalar_one_or_none()

    txn_result = await db.execute(
        select(InventoryTransaction)
        .where(InventoryTransaction.inventory_id == inv.id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(20)
    )
    transactions = [TransactionResponse.model_validate(t) for t in txn_result.scalars().all()]

    data = _build_inventory_response(inv, product_name).model_dump()
    data["recent_transactions"] = transactions
    return InventoryDetailResponse(**data)
