import enum

from sqlalchemy import Column, Date, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class PaymentMethod(str, enum.Enum):
    cash = "cash"
    bank_transfer = "bank_transfer"
    upi = "upi"
    card = "card"
    cheque = "cheque"
    other = "other"


class Payment(BaseModel):
    __tablename__ = "payments"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    invoice_id = Column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    client_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    amount = Column(Numeric(15, 2), nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(
        Enum(PaymentMethod, name="payment_method_enum"),
        default=PaymentMethod.bank_transfer,
        nullable=False,
    )

    reference_number = Column(String(100), nullable=True, index=True)
    reference = Column(String(200), nullable=True)
    recorded_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes = Column(Text, nullable=True)
    receipt_url = Column(Text, nullable=True)

    # Relationships
    company = relationship("Company", back_populates="payments")
    invoice = relationship("Invoice", back_populates="payments")
    client = relationship("Client", back_populates="payments")

    def __repr__(self) -> str:
        return f"<Payment {self.amount} for Invoice {self.invoice_id}>"
