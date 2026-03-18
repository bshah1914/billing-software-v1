from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AIInvoiceRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=5000)


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    context: Optional[str] = Field(None, max_length=10000)


class AIChatResponse(BaseModel):
    response: str
    data: Optional[dict[str, Any]] = None


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PaymentPrediction(BaseModel):
    invoice_id: UUID
    client_name: str
    amount: Decimal
    predicted_payment_date: date
    risk_score: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)


class RevenueForecast(BaseModel):
    period: str
    predicted_revenue: Decimal
    confidence: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)


class InsightPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BusinessInsight(BaseModel):
    category: str
    title: str
    description: str
    priority: InsightPriority
