import enum

from sqlalchemy import Boolean, Column, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class NotificationType(str, enum.Enum):
    invoice_sent = "invoice_sent"
    payment_received = "payment_received"
    payment_reminder = "payment_reminder"
    invoice_overdue = "invoice_overdue"
    invoice_viewed = "invoice_viewed"


class Notification(BaseModel):
    __tablename__ = "notifications"

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    type = Column(
        Enum(NotificationType, name="notification_type_enum"),
        nullable=False,
    )
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    extra_data = Column("metadata", JSON, nullable=True)

    # Relationships
    company = relationship("Company", back_populates="notifications")
    user = relationship("User", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification {self.title}>"
