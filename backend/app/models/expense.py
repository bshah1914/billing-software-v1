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

from app.models.base import BaseModel


class Expense(BaseModel):
    __tablename__ = "expenses"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    category = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    expense_date = Column(Date, nullable=False)

    payment_method = Column(String(20), nullable=False)
    reference_number = Column(String(100), nullable=True)
    vendor_name = Column(String(200), nullable=True)
    receipt_url = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    is_recurring = Column(Boolean, default=False, nullable=False)
    recurring_interval = Column(String(20), nullable=True)

    tax_amount = Column(Numeric(15, 2), default=0, nullable=False)
    is_deductible = Column(Boolean, default=True, nullable=False)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_deleted = Column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<Expense {self.category} - {self.amount}>"
