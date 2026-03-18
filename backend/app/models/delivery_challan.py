from sqlalchemy import (
    Boolean,
    Column,
    Date,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DeliveryChallan(BaseModel):
    __tablename__ = "delivery_challans"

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

    challan_number = Column(String(50), nullable=False, index=True)
    status = Column(String(20), default="draft", nullable=False, index=True)

    dispatch_date = Column(Date, nullable=False)
    delivery_date = Column(Date, nullable=True)

    transport_mode = Column(String(50), nullable=True)
    vehicle_number = Column(String(50), nullable=True)
    tracking_number = Column(String(100), nullable=True)

    notes = Column(Text, nullable=True)
    shipping_address = Column(Text, nullable=True)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    items = relationship(
        "DeliveryChallanItem",
        back_populates="delivery_challan",
        cascade="all, delete-orphan",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<DeliveryChallan {self.challan_number}>"
