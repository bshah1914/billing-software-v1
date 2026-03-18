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


class CreditNoteStatus(str, enum.Enum):
    draft = "draft"
    issued = "issued"
    applied = "applied"
    cancelled = "cancelled"


class CreditNote(BaseModel):
    __tablename__ = "credit_notes"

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
    invoice_id = Column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    credit_note_number = Column(String(50), nullable=False, index=True)
    status = Column(
        Enum(CreditNoteStatus, name="credit_note_status_enum"),
        default=CreditNoteStatus.draft,
        nullable=False,
        index=True,
    )

    issue_date = Column(Date, nullable=False)

    currency = Column(String(3), default="INR", nullable=False)

    # Amounts
    subtotal = Column(Numeric(15, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0, nullable=False)
    total_amount = Column(Numeric(15, 2), default=0, nullable=False)

    # Details
    reason = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    company = relationship("Company", backref="credit_notes")
    client = relationship("Client", backref="credit_notes")
    invoice = relationship("Invoice", backref="credit_notes")
    items = relationship(
        "CreditNoteItem",
        back_populates="credit_note",
        cascade="all, delete-orphan",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<CreditNote {self.credit_note_number}>"
