from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
import re


class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    gst_number: Optional[str] = Field(None, max_length=15)
    pan_number: Optional[str] = Field(None, max_length=10)

    @field_validator("gst_number")
    @classmethod
    def validate_gst(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}$"
            if not re.match(pattern, v.upper()):
                raise ValueError("Invalid GST number format")
            return v.upper()
        return v

    @field_validator("pan_number")
    @classmethod
    def validate_pan(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^[A-Z]{5}\d{4}[A-Z]{1}$"
            if not re.match(pattern, v.upper()):
                raise ValueError("Invalid PAN number format")
            return v.upper()
        return v


class CompanyUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    website: Optional[str] = Field(None, max_length=500)
    gst_number: Optional[str] = Field(None, max_length=15)
    pan_number: Optional[str] = Field(None, max_length=10)
    cin_number: Optional[str] = Field(None, max_length=21)
    address_line1: Optional[str] = Field(None, max_length=500)
    address_line2: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    pincode: Optional[str] = Field(None, max_length=10)
    country: Optional[str] = Field(None, max_length=100)
    brand_color: Optional[str] = Field(None, max_length=7)
    invoice_prefix: Optional[str] = Field(None, max_length=10)

    @field_validator("gst_number")
    @classmethod
    def validate_gst(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}$"
            if not re.match(pattern, v.upper()):
                raise ValueError("Invalid GST number format")
            return v.upper()
        return v

    @field_validator("pan_number")
    @classmethod
    def validate_pan(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^[A-Z]{5}\d{4}[A-Z]{1}$"
            if not re.match(pattern, v.upper()):
                raise ValueError("Invalid PAN number format")
            return v.upper()
        return v

    @field_validator("brand_color")
    @classmethod
    def validate_brand_color(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not re.match(r"^#[0-9A-Fa-f]{6}$", v):
                raise ValueError("Brand color must be a valid hex color (e.g., #FF5733)")
        return v


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    phone: Optional[str] = None
    website: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    cin_number: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = None
    logo_url: Optional[str] = None
    brand_color: Optional[str] = None
    invoice_prefix: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None


class MonthlyRevenue(BaseModel):
    month: str
    amount: Decimal


class RecentInvoice(BaseModel):
    id: UUID
    invoice_number: str
    client_name: str
    amount: Decimal
    status: str
    issue_date: datetime


class CompanyStats(BaseModel):
    total_revenue: Decimal = Field(default=Decimal("0.00"))
    outstanding_amount: Decimal = Field(default=Decimal("0.00"))
    total_clients: int = 0
    total_invoices: int = 0
    monthly_revenue: list[MonthlyRevenue] = []
    recent_invoices: list[RecentInvoice] = []
