from sqlalchemy import Column, ForeignKey, Numeric, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class CreditNoteItem(BaseModel):
    __tablename__ = "credit_note_items"

    credit_note_id = Column(
        UUID(as_uuid=True),
        ForeignKey("credit_notes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    description = Column(Text, nullable=False)
    quantity = Column(Numeric(10, 2), default=1, nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    tax_rate = Column(Numeric(5, 2), default=0, nullable=False)
    line_total = Column(Numeric(15, 2), default=0, nullable=False)

    # Relationships
    credit_note = relationship("CreditNote", back_populates="items")

    def __repr__(self) -> str:
        return f"<CreditNoteItem {self.description[:30]}>"
