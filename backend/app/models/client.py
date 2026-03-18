from sqlalchemy import Boolean, Column, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Client(BaseModel):
    __tablename__ = "clients"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(20), nullable=True)
    company_name = Column(String(255), nullable=True)

    # Tax identifiers
    gst_number = Column(String(20), nullable=True)
    pan_number = Column(String(10), nullable=True)

    # Addresses stored as JSON: {"line1": "", "line2": "", "city": "", ...}
    billing_address = Column(JSON, nullable=True)
    shipping_address = Column(JSON, nullable=True)

    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)
    country = Column(String(100), default="India", nullable=True)

    contact_person = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    total_revenue = Column(Numeric(15, 2), default=0, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    company = relationship("Company", back_populates="clients")
    invoices = relationship("Invoice", back_populates="client", lazy="dynamic")
    payments = relationship("Payment", back_populates="client", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Client {self.name}>"
