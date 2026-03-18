import enum

from sqlalchemy import Boolean, Column, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ProductType(str, enum.Enum):
    product = "product"
    service = "service"


class Product(BaseModel):
    __tablename__ = "products"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    type = Column(
        Enum(ProductType, name="product_type_enum"),
        default=ProductType.product,
        nullable=False,
    )

    price = Column(Numeric(15, 2), nullable=False, default=0)
    unit = Column(String(50), default="unit", nullable=True)
    hsn_sac_code = Column(String(20), nullable=True)
    gst_rate = Column(Numeric(5, 2), default=18.00, nullable=False)
    category = Column(String(100), nullable=True, index=True)
    sku = Column(String(50), nullable=True, index=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    company = relationship("Company", back_populates="products")
    invoice_items = relationship("InvoiceItem", back_populates="product", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Product {self.name}>"
