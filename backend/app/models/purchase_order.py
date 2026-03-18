from sqlalchemy import (
    Boolean,
    Column,
    Date,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class PurchaseOrder(BaseModel):
    __tablename__ = "purchase_orders"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    vendor_name = Column(String(200), nullable=False)
    vendor_email = Column(String(255), nullable=True)
    vendor_phone = Column(String(20), nullable=True)
    vendor_gstin = Column(String(20), nullable=True)

    po_number = Column(String(50), nullable=False, index=True)
    status = Column(String(20), default="draft", nullable=False, index=True)

    issue_date = Column(Date, nullable=False)
    expected_date = Column(Date, nullable=True)

    currency = Column(String(3), default="INR", nullable=False)

    subtotal = Column(Numeric(15, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(15, 2), default=0, nullable=False)
    discount_amount = Column(Numeric(15, 2), default=0, nullable=False)
    total_amount = Column(Numeric(15, 2), default=0, nullable=False)

    notes = Column(Text, nullable=True)
    terms = Column(Text, nullable=True)
    shipping_address = Column(Text, nullable=True)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    items = relationship(
        "PurchaseOrderItem",
        back_populates="purchase_order",
        cascade="all, delete-orphan",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<PurchaseOrder {self.po_number}>"
