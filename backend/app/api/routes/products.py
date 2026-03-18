"""
Product / Service CRUD routes with search, filtering by type and category, and pagination.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.product import Product
from app.models.user import User

router = APIRouter(prefix="/products", tags=["Products"])


# ---------------------------------------------------------------------------
# Schemas – aligned with Product DB model
# ---------------------------------------------------------------------------

class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    type: str = Field(..., pattern=r"^(product|service)$")
    category: Optional[str] = Field(None, max_length=100)
    price: Decimal = Field(..., ge=0, decimal_places=2)
    unit: Optional[str] = Field(None, max_length=50)
    gst_rate: Decimal = Field(default=Decimal("18"), ge=0, le=100, decimal_places=2)
    hsn_sac_code: Optional[str] = Field(None, max_length=20)
    sku: Optional[str] = Field(None, max_length=50)


class CreateProductRequest(ProductBase):
    pass


class UpdateProductRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    type: Optional[str] = Field(None, pattern=r"^(product|service)$")
    category: Optional[str] = Field(None, max_length=100)
    price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    unit: Optional[str] = Field(None, max_length=50)
    gst_rate: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    hsn_sac_code: Optional[str] = Field(None, max_length=20)
    sku: Optional[str] = Field(None, max_length=50)


class ProductResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    type: str
    category: Optional[str] = None
    price: Decimal
    unit: Optional[str] = None
    gst_rate: Decimal
    hsn_sac_code: Optional[str] = None
    sku: Optional[str] = None
    is_deleted: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_product_or_404(
    db: AsyncSession, product_id: UUID, company_id: UUID
) -> Product:
    result = await db.execute(
        select(Product).where(
            Product.id == product_id,
            Product.company_id == company_id,
            Product.is_deleted == False,
        )
    )
    product = result.scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return product


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=ProductListResponse,
    summary="List products and services",
)
async def list_products(
    search: Optional[str] = Query(None, max_length=200),
    type: Optional[str] = Query(None, pattern=r"^(product|service)$"),
    category: Optional[str] = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProductListResponse:
    company_id = current_user.company_id
    filters = [Product.company_id == company_id, Product.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.sku.ilike(pattern),
            )
        )
    if type:
        filters.append(Product.type == type)
    if category:
        filters.append(Product.category == category)

    count_result = await db.execute(
        select(func.count(Product.id)).where(*filters)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Product)
        .where(*filters)
        .order_by(Product.name.asc())
        .offset(offset)
        .limit(page_size)
    )
    products = result.scalars().all()

    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product or service",
)
async def create_product(
    payload: CreateProductRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProductResponse:
    product = Product(
        **payload.model_dump(exclude_unset=True),
        company_id=current_user.company_id,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return ProductResponse.model_validate(product)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get product detail",
)
async def get_product(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProductResponse:
    product = await _get_product_or_404(db, product_id, current_user.company_id)
    return ProductResponse.model_validate(product)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update a product or service",
)
async def update_product(
    product_id: UUID,
    payload: UpdateProductRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProductResponse:
    product = await _get_product_or_404(db, product_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    for field, value in update_data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return ProductResponse.model_validate(product)


@router.delete(
    "/{product_id}",
    response_model=MessageResponse,
    summary="Soft-delete a product or service",
)
async def delete_product(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    product = await _get_product_or_404(db, product_id, current_user.company_id)
    product.is_deleted = True
    await db.commit()
    return MessageResponse(message="Product deleted successfully.")
