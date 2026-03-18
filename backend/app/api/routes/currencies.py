"""
Currency routes: list active currencies and update exchange rates.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.currency import Currency
from app.models.user import User

router = APIRouter(prefix="/currencies", tags=["Currencies"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CurrencyResponse(BaseModel):
    id: int
    code: str
    name: str
    symbol: str
    exchange_rate_to_inr: Decimal
    is_active: bool
    updated_at: datetime

    model_config = {"from_attributes": True}


class CurrencyListResponse(BaseModel):
    items: List[CurrencyResponse]


class UpdateExchangeRateRequest(BaseModel):
    exchange_rate_to_inr: Decimal = Field(..., gt=0)


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=CurrencyListResponse,
    summary="List all active currencies",
)
async def list_currencies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CurrencyListResponse:
    result = await db.execute(
        select(Currency).where(Currency.is_active == True).order_by(Currency.code.asc())
    )
    currencies = result.scalars().all()
    return CurrencyListResponse(
        items=[CurrencyResponse.model_validate(c) for c in currencies]
    )


@router.put(
    "/{code}/rate",
    response_model=CurrencyResponse,
    summary="Update exchange rate (admin only)",
)
async def update_exchange_rate(
    code: str,
    payload: UpdateExchangeRateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CurrencyResponse:
    """Update the exchange rate for a currency. Only owners and admins may do this."""
    if current_user.role not in ("owner", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions. Only admin or owner can update exchange rates.",
        )

    result = await db.execute(
        select(Currency).where(Currency.code == code.upper())
    )
    currency = result.scalar_one_or_none()
    if currency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Currency with code '{code.upper()}' not found.",
        )

    currency.exchange_rate_to_inr = payload.exchange_rate_to_inr
    await db.commit()
    await db.refresh(currency)
    return CurrencyResponse.model_validate(currency)
