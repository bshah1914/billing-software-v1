from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductType(str, Enum):
    PRODUCT = "product"
    SERVICE = "service"


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    type: ProductType
    price: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    unit: Optional[str] = Field(None, max_length=50)
    hsn_sac_code: Optional[str] = Field(None, max_length=20)
    gst_rate: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)
    category: Optional[str] = Field(None, max_length=100)
    sku: Optional[str] = Field(None, max_length=50)

    @field_validator("price")
    @classmethod
    def validate_price(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Price must be a positive amount")
        return v.quantize(Decimal("0.01"))

    @field_validator("gst_rate")
    @classmethod
    def validate_gst_rate(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    type: Optional[ProductType] = None
    price: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    unit: Optional[str] = Field(None, max_length=50)
    hsn_sac_code: Optional[str] = Field(None, max_length=20)
    gst_rate: Optional[Decimal] = Field(None, ge=0, le=100, max_digits=5, decimal_places=2)
    category: Optional[str] = Field(None, max_length=100)
    sku: Optional[str] = Field(None, max_length=50)

    @field_validator("price")
    @classmethod
    def validate_price(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v <= 0:
            raise ValueError("Price must be a positive amount")
        if v is not None:
            return v.quantize(Decimal("0.01"))
        return v

    @field_validator("gst_rate")
    @classmethod
    def validate_gst_rate(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None:
            return v.quantize(Decimal("0.01"))
        return v


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    name: str
    description: Optional[str] = None
    type: ProductType
    price: Decimal
    unit: Optional[str] = None
    hsn_sac_code: Optional[str] = None
    gst_rate: Decimal
    category: Optional[str] = None
    sku: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
