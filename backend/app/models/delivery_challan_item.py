from sqlalchemy import Column, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DeliveryChallanItem(BaseModel):
    __tablename__ = "delivery_challan_items"

    delivery_challan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("delivery_challans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    description = Column(Text, nullable=False)
    quantity = Column(Numeric(10, 2), default=1, nullable=False)
    unit = Column(String(20), nullable=True)

    # Relationships
    delivery_challan = relationship("DeliveryChallan", back_populates="items")

    def __repr__(self) -> str:
        return f"<DeliveryChallanItem {self.description[:30]}>"
