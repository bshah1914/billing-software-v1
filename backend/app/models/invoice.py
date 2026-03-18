import enum

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class InvoiceType(str, enum.Enum):
    invoice = "invoice"
    proforma = "proforma"
    credit_note = "credit_note"
    quotation = "quotation"
    purchase_order = "purchase_order"


class InvoiceStatus(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    viewed = "viewed"
    paid = "paid"
    partially_paid = "partially_paid"
    overdue = "overdue"
    cancelled = "cancelled"


class DiscountType(str, enum.Enum):
    percentage = "percentage"
    flat = "flat"


class RecurringInterval(str, enum.Enum):
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"
    half_yearly = "half_yearly"
    yearly = "yearly"


class Invoice(BaseModel):
    __tablename__ = "invoices"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    client_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    invoice_number = Column(String(50), nullable=False, index=True)
    invoice_type = Column(
        Enum(InvoiceType, name="invoice_type_enum"),
        default=InvoiceType.invoice,
        nullable=False,
    )
    status = Column(
        Enum(InvoiceStatus, name="invoice_status_enum"),
        default=InvoiceStatus.draft,
        nullable=False,
        index=True,
    )

    issue_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)

    currency = Column(String(3), default="INR", nullable=False)
    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Amounts
    subtotal = Column(Numeric(15, 2), default=0, nullable=False)
    discount_amount = Column(Numeric(15, 2), default=0, nullable=False)
    discount_type = Column(
        Enum(DiscountType, name="discount_type_enum"),
        default=DiscountType.percentage,
        nullable=True,
    )

    # GST breakdown
    cgst_amount = Column(Numeric(15, 2), default=0, nullable=False)
    sgst_amount = Column(Numeric(15, 2), default=0, nullable=False)
    igst_amount = Column(Numeric(15, 2), default=0, nullable=False)
    total_tax = Column(Numeric(15, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0, nullable=False)

    total_amount = Column(Numeric(15, 2), default=0, nullable=False)
    amount_paid = Column(Numeric(15, 2), default=0, nullable=False)
    balance_due = Column(Numeric(15, 2), default=0, nullable=False)

    # Notes
    notes = Column(Text, nullable=True)
    terms = Column(Text, nullable=True)

    # Recurring
    is_recurring = Column(Boolean, default=False, nullable=False)
    recurring_interval = Column(
        Enum(RecurringInterval, name="recurring_interval_enum"),
        nullable=True,
    )
    next_recurring_date = Column(Date, nullable=True)

    # Tracking
    pdf_url = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    viewed_at = Column(DateTime(timezone=True), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    company = relationship("Company", back_populates="invoices")
    client = relationship("Client", back_populates="invoices")
    items = relationship(
        "InvoiceItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
        lazy="joined",
    )
    payments = relationship("Payment", back_populates="invoice", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Invoice {self.invoice_number}>"
