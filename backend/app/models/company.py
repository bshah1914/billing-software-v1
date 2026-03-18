import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class SubscriptionPlan(str, enum.Enum):
    free = "free"
    starter = "starter"
    professional = "professional"
    enterprise = "enterprise"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    trialing = "trialing"
    past_due = "past_due"
    cancelled = "cancelled"
    expired = "expired"


class Company(BaseModel):
    __tablename__ = "companies"

    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    website = Column(String(255), nullable=True)

    # Tax / registration numbers
    gst_number = Column(String(20), nullable=True, index=True)
    pan_number = Column(String(10), nullable=True)
    cin_number = Column(String(21), nullable=True)

    # Address
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)
    country = Column(String(100), default="India", nullable=False)

    # Branding
    logo_url = Column(Text, nullable=True)
    brand_color = Column(String(7), default="#4F46E5", nullable=True)

    # Banking details
    bank_name = Column(String(255), nullable=True)
    bank_account_name = Column(String(255), nullable=True)
    bank_account_number = Column(String(30), nullable=True)
    bank_ifsc_code = Column(String(11), nullable=True)
    bank_branch = Column(String(255), nullable=True)
    bank_swift_code = Column(String(11), nullable=True)
    upi_id = Column(String(100), nullable=True)

    # Invoice settings
    invoice_prefix = Column(String(10), default="INV", nullable=False)
    next_invoice_number = Column(Integer, default=1, nullable=False)

    # Subscription
    subscription_plan = Column(
        Enum(SubscriptionPlan, name="subscription_plan_enum"),
        default=SubscriptionPlan.free,
        nullable=False,
    )
    subscription_status = Column(
        Enum(SubscriptionStatus, name="subscription_status_enum"),
        default=SubscriptionStatus.trialing,
        nullable=False,
    )
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    users = relationship("User", back_populates="company", lazy="dynamic")
    clients = relationship("Client", back_populates="company", lazy="dynamic")
    products = relationship("Product", back_populates="company", lazy="dynamic")
    invoices = relationship("Invoice", back_populates="company", lazy="dynamic")
    payments = relationship("Payment", back_populates="company", lazy="dynamic")
    notifications = relationship("Notification", back_populates="company", lazy="dynamic")
    audit_logs = relationship("AuditLog", back_populates="company", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Company {self.name}>"
