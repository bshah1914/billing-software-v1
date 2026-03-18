from sqlalchemy import Column, ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ProformaItem(BaseModel):
    __tablename__ = "proforma_items"

    proforma_id = Column(
        UUID(as_uuid=True),
        ForeignKey("proforma_invoices.id", ondelete="CASCADE"),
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
    unit_price = Column(Numeric(15, 2), nullable=False)
    tax_rate = Column(Numeric(5, 2), default=0, nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0, nullable=False)
    line_total = Column(Numeric(15, 2), default=0, nullable=False)

    # Relationships
    proforma_invoice = relationship("ProformaInvoice", back_populates="items")
    product = relationship("Product")

    def __repr__(self) -> str:
        return f"<ProformaItem {self.description[:30]}>"
