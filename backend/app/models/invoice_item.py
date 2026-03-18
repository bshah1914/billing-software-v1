from sqlalchemy import Column, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class InvoiceItem(BaseModel):
    __tablename__ = "invoice_items"

    invoice_id = Column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="CASCADE"),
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

    discount_percent = Column(Numeric(5, 2), default=0, nullable=False)
    discount_amount = Column(Numeric(15, 2), default=0, nullable=False)

    hsn_sac_code = Column(String(20), nullable=True)
    gst_rate = Column(Numeric(5, 2), default=18.00, nullable=False)

    # GST breakdown
    cgst_amount = Column(Numeric(15, 2), default=0, nullable=False)
    sgst_amount = Column(Numeric(15, 2), default=0, nullable=False)
    igst_amount = Column(Numeric(15, 2), default=0, nullable=False)

    tax_rate = Column(Numeric(5, 2), default=0, nullable=False)
    line_total = Column(Numeric(15, 2), default=0, nullable=False)

    total_amount = Column(Numeric(15, 2), default=0, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)

    # Relationships
    invoice = relationship("Invoice", back_populates="items")
    product = relationship("Product", back_populates="invoice_items")

    def __repr__(self) -> str:
        return f"<InvoiceItem {self.description[:30]}>"
