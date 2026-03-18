from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Inventory(BaseModel):
    __tablename__ = "inventory"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    current_stock = Column(Numeric(10, 2), default=0, nullable=False)
    low_stock_threshold = Column(Numeric(10, 2), default=10, nullable=False)
    unit = Column(String(50), default="unit", nullable=False)
    warehouse_location = Column(String(255), nullable=True)
    last_restocked_at = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    company = relationship("Company")
    product = relationship("Product")
    transactions = relationship("InventoryTransaction", back_populates="inventory", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Inventory product_id={self.product_id} stock={self.current_stock}>"
