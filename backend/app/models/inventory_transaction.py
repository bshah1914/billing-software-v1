from sqlalchemy import Column, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class InventoryTransaction(BaseModel):
    __tablename__ = "inventory_transactions"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    inventory_id = Column(
        UUID(as_uuid=True),
        ForeignKey("inventory.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    type = Column(String(50), nullable=False)  # purchase / sale / adjustment / return
    quantity = Column(Numeric(10, 2), nullable=False)
    reference_type = Column(String(50), nullable=True)  # invoice / purchase_order / manual
    reference_id = Column(UUID(as_uuid=True), nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    inventory = relationship("Inventory", back_populates="transactions")

    def __repr__(self) -> str:
        return f"<InventoryTransaction type={self.type} qty={self.quantity}>"
