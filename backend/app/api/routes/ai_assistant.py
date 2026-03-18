"""
AI assistant routes for natural-language invoice generation, chat, payment predictions,
revenue forecasting, and business insights.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.ai.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class GenerateInvoiceRequest(BaseModel):
    """Natural language description of an invoice to generate."""
    prompt: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Natural language description, e.g. 'Create an invoice for Acme Corp for 10 hours of consulting at $150/hr'",
    )


class GeneratedLineItem(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")


class GeneratedInvoice(BaseModel):
    client_name: Optional[str] = None
    client_id: Optional[UUID] = None
    issue_date: date
    due_date: date
    currency: str = "INR"
    items: List[GeneratedLineItem]
    notes: Optional[str] = None
    confidence: float = Field(ge=0, le=1, description="Confidence score of the extraction")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    suggested_actions: List[str] = []


class PaymentPrediction(BaseModel):
    invoice_id: UUID
    invoice_number: str
    client_name: str
    amount_due: Decimal
    due_date: date
    predicted_payment_date: Optional[date] = None
    risk_score: float = Field(ge=0, le=1, description="Probability of late payment")
    risk_level: str


class PaymentPredictionsResponse(BaseModel):
    predictions: List[PaymentPrediction]
    high_risk_count: int
    total_at_risk: Decimal


class ForecastPeriod(BaseModel):
    period: str
    predicted_revenue: Decimal
    lower_bound: Decimal
    upper_bound: Decimal


class RevenueForecastResponse(BaseModel):
    forecast: List[ForecastPeriod]
    total_predicted: Decimal
    model_accuracy: float


class Insight(BaseModel):
    category: str
    title: str
    description: str
    severity: str = Field(pattern=r"^(info|warning|critical)$")
    suggested_action: Optional[str] = None


class InsightsResponse(BaseModel):
    insights: List[Insight]
    generated_at: datetime


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/generate-invoice",
    response_model=GeneratedInvoice,
    summary="Generate an invoice from natural language",
)
async def generate_invoice(
    payload: GenerateInvoiceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GeneratedInvoice:
    """
    Parse a natural-language description and return structured invoice data.
    The caller can then use the invoices endpoint to persist it.
    """
    result = await AIService.generate_invoice_from_prompt(
        db=db,
        company_id=current_user.company_id,
        prompt=payload.prompt,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not parse the prompt into a valid invoice. Please provide more detail.",
        )

    return result


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat with AI assistant about business data",
)
async def chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """
    Converse with an AI assistant that has context about the company's billing data.
    Supports follow-up questions via conversation_id.
    """
    response = await AIService.chat(
        db=db,
        company_id=current_user.company_id,
        user_id=current_user.id,
        message=payload.message,
        conversation_id=payload.conversation_id,
    )

    return response


@router.get(
    "/payment-predictions",
    response_model=PaymentPredictionsResponse,
    summary="Get late payment predictions",
)
async def payment_predictions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentPredictionsResponse:
    """
    Analyse outstanding invoices and predict which are likely to be paid late,
    using historical payment patterns and client behaviour.
    """
    predictions = await AIService.predict_late_payments(
        db=db,
        company_id=current_user.company_id,
    )

    high_risk = [p for p in predictions if p.risk_level == "high"]
    total_at_risk = sum(p.amount_due for p in high_risk)

    return PaymentPredictionsResponse(
        predictions=predictions,
        high_risk_count=len(high_risk),
        total_at_risk=total_at_risk,
    )


@router.get(
    "/revenue-forecast",
    response_model=RevenueForecastResponse,
    summary="Get revenue forecast",
)
async def revenue_forecast(
    months_ahead: int = 6,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RevenueForecastResponse:
    """
    Forecast future revenue based on historical trends, recurring invoices,
    and seasonal patterns.
    """
    if months_ahead < 1 or months_ahead > 24:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="months_ahead must be between 1 and 24.",
        )

    forecast = await AIService.forecast_revenue(
        db=db,
        company_id=current_user.company_id,
        months_ahead=months_ahead,
    )

    return forecast


@router.get(
    "/insights",
    response_model=InsightsResponse,
    summary="Get AI-powered business insights",
)
async def business_insights(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InsightsResponse:
    """
    Generate actionable business insights and suggestions by analysing
    invoicing patterns, payment behaviour, and revenue trends.
    """
    insights = await AIService.generate_insights(
        db=db,
        company_id=current_user.company_id,
    )

    return InsightsResponse(
        insights=insights,
        generated_at=datetime.utcnow(),
    )
