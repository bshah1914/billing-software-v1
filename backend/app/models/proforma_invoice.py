import enum

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ProformaStatus(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    accepted = "accepted"
    converted = "converted"
    cancelled = "cancelled"


class ProformaInvoice(BaseModel):
    __tablename__ = "proforma_invoices"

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

    proforma_number = Column(String(50), nullable=False, index=True)
    status = Column(
        Enum(ProformaStatus, name="proforma_status_enum"),
        default=ProformaStatus.draft,
        nullable=False,
        index=True,
    )

    issue_date = Column(Date, nullable=False)
    valid_until = Column(Date, nullable=False)

    currency = Column(String(3), default="INR", nullable=False)

    # Amounts
    subtotal = Column(Numeric(15, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0, nullable=False)
    discount_amount = Column(Numeric(15, 2), default=0, nullable=False)
    total_amount = Column(Numeric(15, 2), default=0, nullable=False)

    # Notes
    notes = Column(Text, nullable=True)
    terms = Column(Text, nullable=True)

    # Conversion tracking
    converted_to_invoice_id = Column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    company = relationship("Company", backref="proforma_invoices")
    client = relationship("Client", backref="proforma_invoices")
    items = relationship(
        "ProformaItem",
        back_populates="proforma_invoice",
        cascade="all, delete-orphan",
        lazy="joined",
    )
    converted_invoice = relationship("Invoice", foreign_keys=[converted_to_invoice_id])

    def __repr__(self) -> str:
        return f"<ProformaInvoice {self.proforma_number}>"
