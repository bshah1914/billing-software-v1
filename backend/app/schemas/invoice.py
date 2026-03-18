from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class InvoiceType(str, Enum):
    STANDARD = "standard"
    RECURRING = "recurring"
    PROFORMA = "proforma"
    CREDIT_NOTE = "credit_note"
    DEBIT_NOTE = "debit_note"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class DiscountType(str, Enum):
    PERCENTAGE = "percentage"
    FIXED = "fixed"


class RecurringInterval(str, Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    HALF_YEARLY = "half_yearly"
    YEARLY = "yearly"


# ── Invoice Item Schemas ──────────────────────────────────────────────

class InvoiceItemCreate(BaseModel):
    product_id: Optional[UUID] = None
    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    unit_price: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    discount_percent: Optional[Decimal] = Field(
        None, ge=0, le=100, max_digits=5, decimal_places=2
    )
    hsn_sac_code: Optional[str] = Field(None, max_length=20)
    gst_rate: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)
    sort_order: Optional[int] = Field(None, ge=0)

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))

    @field_validator("unit_price")
    @classmethod
    def validate_unit_price(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class InvoiceItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    invoice_id: UUID
    product_id: Optional[UUID] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    discount_percent: Decimal = Decimal("0.00")
    hsn_sac_code: Optional[str] = None
    gst_rate: Decimal
    taxable_amount: Decimal
    cgst_amount: Decimal
    sgst_amount: Decimal
    igst_amount: Decimal
    total_amount: Decimal
    sort_order: int = 0


# ── Invoice Schemas ───────────────────────────────────────────────────

class InvoiceCreate(BaseModel):
    client_id: UUID
    invoice_type: InvoiceType = InvoiceType.STANDARD
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    items: list[InvoiceItemCreate] = Field(..., min_length=1)
    discount_amount: Optional[Decimal] = Field(
        None, ge=0, max_digits=12, decimal_places=2
    )
    discount_type: Optional[DiscountType] = None
    notes: Optional[str] = Field(None, max_length=2000)
    terms_and_conditions: Optional[str] = Field(None, max_length=5000)
    is_recurring: bool = False
    recurring_interval: Optional[RecurringInterval] = None

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[date], info) -> Optional[date]:
        issue = info.data.get("issue_date")
        if v is not None and issue is not None and v < issue:
            raise ValueError("Due date cannot be before issue date")
        return v

    @field_validator("recurring_interval")
    @classmethod
    def validate_recurring_interval(cls, v: Optional[RecurringInterval], info) -> Optional[RecurringInterval]:
        is_recurring = info.data.get("is_recurring", False)
        if is_recurring and v is None:
            raise ValueError("Recurring interval is required when is_recurring is True")
        return v


class InvoiceUpdate(BaseModel):
    client_id: Optional[UUID] = None
    invoice_type: Optional[InvoiceType] = None
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    items: Optional[list[InvoiceItemCreate]] = None
    discount_amount: Optional[Decimal] = Field(
        None, ge=0, max_digits=12, decimal_places=2
    )
    discount_type: Optional[DiscountType] = None
    notes: Optional[str] = Field(None, max_length=2000)
    terms_and_conditions: Optional[str] = Field(None, max_length=5000)
    is_recurring: Optional[bool] = None
    recurring_interval: Optional[RecurringInterval] = None


class InvoicePaymentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: Decimal
    payment_date: date
    payment_method: str
    reference_number: Optional[str] = None


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    client_id: UUID
    client_name: str = ""
    invoice_number: str
    invoice_type: InvoiceType
    status: InvoiceStatus
    issue_date: date
    due_date: date
    subtotal: Decimal
    discount_amount: Decimal = Decimal("0.00")
    discount_type: Optional[DiscountType] = None
    taxable_amount: Decimal
    cgst_total: Decimal
    sgst_total: Decimal
    igst_total: Decimal
    total_tax: Decimal
    total_amount: Decimal
    amount_paid: Decimal = Decimal("0.00")
    amount_due: Decimal
    notes: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    is_recurring: bool = False
    recurring_interval: Optional[RecurringInterval] = None
    items: list[InvoiceItemResponse] = []
    payments: list[InvoicePaymentSummary] = []
    created_at: datetime
    updated_at: Optional[datetime] = None


class InvoiceListResponse(BaseModel):
    items: list[InvoiceResponse]
    total: int
    page: int
    page_size: int


class InvoiceSendRequest(BaseModel):
    email: Optional[EmailStr] = None
    message: Optional[str] = Field(None, max_length=2000)
