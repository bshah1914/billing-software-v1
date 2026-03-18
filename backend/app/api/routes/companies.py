"""
Company management routes for profile, branding, logo upload, and dashboard statistics.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.company import Company
from app.models.client import Client
from app.models.invoice import Invoice
from app.services.storage_service import StorageService

router = APIRouter(prefix="/companies", tags=["Companies"])


# ---------------------------------------------------------------------------
# Schemas – aligned with Company DB model
# ---------------------------------------------------------------------------

class CompanyResponse(BaseModel):
    id: UUID
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    cin_number: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = None
    logo_url: Optional[str] = None
    brand_color: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc_code: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_swift_code: Optional[str] = None
    upi_id: Optional[str] = None
    invoice_prefix: Optional[str] = None
    next_invoice_number: int = 1
    subscription_plan: Optional[str] = None
    subscription_status: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateCompanyRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    gst_number: Optional[str] = Field(None, max_length=20)
    pan_number: Optional[str] = Field(None, max_length=10)
    cin_number: Optional[str] = Field(None, max_length=21)
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = Field(None, max_length=10)
    country: Optional[str] = None
    invoice_prefix: Optional[str] = Field(None, max_length=10)
    brand_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    bank_name: Optional[str] = Field(None, max_length=255)
    bank_account_name: Optional[str] = Field(None, max_length=255)
    bank_account_number: Optional[str] = Field(None, max_length=30)
    bank_ifsc_code: Optional[str] = Field(None, max_length=11)
    bank_branch: Optional[str] = Field(None, max_length=255)
    bank_swift_code: Optional[str] = Field(None, max_length=11)
    upi_id: Optional[str] = Field(None, max_length=100)


class BrandingRequest(BaseModel):
    brand_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")


class LogoResponse(BaseModel):
    logo_url: str


class DashboardStats(BaseModel):
    total_revenue: Decimal
    total_outstanding: Decimal
    total_clients: int
    total_invoices: int
    overdue_invoices: int
    paid_invoices: int
    revenue_this_month: Decimal
    revenue_last_month: Decimal


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_company(db: AsyncSession, company_id: UUID) -> Company:
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")
    return company


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/me", response_model=CompanyResponse, summary="Get current company profile")
async def get_company(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CompanyResponse:
    company = await _get_company(db, current_user.company_id)
    return CompanyResponse.model_validate(company)


@router.put("/me", response_model=CompanyResponse, summary="Update company profile")
async def update_company(
    payload: UpdateCompanyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CompanyResponse:
    if current_user.role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    company = await _get_company(db, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No fields provided.")

    for field, value in update_data.items():
        setattr(company, field, value)

    await db.commit()
    await db.refresh(company)
    return CompanyResponse.model_validate(company)


@router.put("/me/logo", response_model=LogoResponse, summary="Upload company logo")
async def upload_logo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LogoResponse:
    if current_user.role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    allowed_types = {"image/png", "image/jpeg", "image/webp", "image/svg+xml"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported file type.")

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Max 5 MB.")

    logo_url = await StorageService.upload_file(
        file_data=contents,
        filename=file.filename or "logo.png",
        content_type=file.content_type or "image/png",
        folder=f"companies/{current_user.company_id}/logo",
    )

    company = await _get_company(db, current_user.company_id)
    company.logo_url = logo_url
    await db.commit()
    return LogoResponse(logo_url=logo_url)


@router.put("/me/branding", response_model=CompanyResponse, summary="Update branding")
async def update_branding(
    payload: BrandingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CompanyResponse:
    if current_user.role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    company = await _get_company(db, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(company, field, value)

    await db.commit()
    await db.refresh(company)
    return CompanyResponse.model_validate(company)


@router.get("/me/stats", response_model=DashboardStats, summary="Get dashboard statistics")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardStats:
    from app.models.payment import Payment
    from datetime import date

    company_id = current_user.company_id
    today = date.today()
    first_of_month = today.replace(day=1)
    if today.month == 1:
        first_of_last_month = today.replace(year=today.year - 1, month=12, day=1)
    else:
        first_of_last_month = today.replace(month=today.month - 1, day=1)

    revenue_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.company_id == company_id)
    )
    total_revenue = revenue_result.scalar()

    outstanding_result = await db.execute(
        select(func.coalesce(func.sum(Invoice.balance_due), 0)).where(
            Invoice.company_id == company_id,
            Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            Invoice.is_deleted == False,
        )
    )
    total_outstanding = outstanding_result.scalar()

    client_count_result = await db.execute(
        select(func.count(Client.id)).where(Client.company_id == company_id, Client.is_deleted == False)
    )
    total_clients = client_count_result.scalar()

    invoice_count_result = await db.execute(
        select(func.count(Invoice.id)).where(Invoice.company_id == company_id, Invoice.is_deleted == False)
    )
    total_invoices = invoice_count_result.scalar()

    overdue_result = await db.execute(
        select(func.count(Invoice.id)).where(
            Invoice.company_id == company_id, Invoice.status == "overdue", Invoice.is_deleted == False
        )
    )
    overdue_invoices = overdue_result.scalar()

    paid_result = await db.execute(
        select(func.count(Invoice.id)).where(
            Invoice.company_id == company_id, Invoice.status == "paid", Invoice.is_deleted == False
        )
    )
    paid_invoices = paid_result.scalar()

    this_month_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.company_id == company_id, Payment.payment_date >= first_of_month
        )
    )
    revenue_this_month = this_month_result.scalar()

    last_month_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.company_id == company_id,
            Payment.payment_date >= first_of_last_month,
            Payment.payment_date < first_of_month,
        )
    )
    revenue_last_month = last_month_result.scalar()

    return DashboardStats(
        total_revenue=total_revenue,
        total_outstanding=total_outstanding,
        total_clients=total_clients,
        total_invoices=total_invoices,
        overdue_invoices=overdue_invoices,
        paid_invoices=paid_invoices,
        revenue_this_month=revenue_this_month,
        revenue_last_month=revenue_last_month,
    )
