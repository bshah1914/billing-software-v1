"""
Lead/CRM routes: full CRUD, pipeline view, and lead-to-client conversion.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.client import Client
from app.models.lead import Lead
from app.models.user import User

router = APIRouter(prefix="/leads", tags=["Leads / CRM"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

VALID_SOURCES = {"website", "referral", "social", "email", "cold_call", "other"}
VALID_STATUSES = {"new", "contacted", "qualified", "proposal", "negotiation", "won", "lost"}


class CreateLeadRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    company_name: Optional[str] = Field(None, max_length=255)
    source: str = Field(default="other")
    status: str = Field(default="new")
    expected_value: Optional[Decimal] = None
    notes: Optional[str] = None
    assigned_to: Optional[UUID] = None
    follow_up_date: Optional[date] = None


class UpdateLeadRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    company_name: Optional[str] = Field(None, max_length=255)
    source: Optional[str] = None
    status: Optional[str] = None
    expected_value: Optional[Decimal] = None
    notes: Optional[str] = None
    assigned_to: Optional[UUID] = None
    follow_up_date: Optional[date] = None


class LeadResponse(BaseModel):
    id: UUID
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company_name: Optional[str] = None
    source: str
    status: str
    expected_value: Optional[Decimal] = None
    notes: Optional[str] = None
    assigned_to: Optional[UUID] = None
    converted_to_client_id: Optional[UUID] = None
    follow_up_date: Optional[date] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LeadListResponse(BaseModel):
    items: List[LeadResponse]
    total: int
    page: int
    page_size: int


class PipelineStage(BaseModel):
    status: str
    count: int
    total_expected_value: Decimal


class PipelineResponse(BaseModel):
    stages: List[PipelineStage]
    total_leads: int
    total_value: Decimal


class ConvertLeadRequest(BaseModel):
    """Optional overrides when converting a lead to a client."""
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_lead_or_404(
    db: AsyncSession, lead_id: UUID, company_id: UUID
) -> Lead:
    result = await db.execute(
        select(Lead).where(
            Lead.id == lead_id,
            Lead.company_id == company_id,
            Lead.is_deleted == False,
        )
    )
    lead = result.scalar_one_or_none()
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    return lead


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/pipeline",
    response_model=PipelineResponse,
    summary="Get leads grouped by status with counts and total expected value",
)
async def get_pipeline(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PipelineResponse:
    company_id = current_user.company_id

    result = await db.execute(
        select(
            Lead.status,
            func.count(Lead.id).label("count"),
            func.coalesce(func.sum(Lead.expected_value), 0).label("total_value"),
        )
        .where(Lead.company_id == company_id, Lead.is_deleted == False)
        .group_by(Lead.status)
    )
    rows = result.all()

    stages = []
    total_leads = 0
    total_value = Decimal("0")
    for row in rows:
        stages.append(PipelineStage(
            status=row.status,
            count=row.count,
            total_expected_value=row.total_value,
        ))
        total_leads += row.count
        total_value += row.total_value

    # Ensure all statuses appear even if empty
    existing_statuses = {s.status for s in stages}
    for s in VALID_STATUSES:
        if s not in existing_statuses:
            stages.append(PipelineStage(status=s, count=0, total_expected_value=Decimal("0")))

    # Sort by pipeline order
    order = list(VALID_STATUSES)
    stages.sort(key=lambda x: order.index(x.status) if x.status in order else 999)

    return PipelineResponse(stages=stages, total_leads=total_leads, total_value=total_value)


@router.get(
    "",
    response_model=LeadListResponse,
    summary="List leads with filters, search, and pagination",
)
async def list_leads(
    search: Optional[str] = Query(None, max_length=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    source: Optional[str] = Query(None),
    assigned_to: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadListResponse:
    company_id = current_user.company_id
    base_filter = [Lead.company_id == company_id, Lead.is_deleted == False]

    if search:
        pattern = f"%{search}%"
        base_filter.append(
            or_(
                Lead.name.ilike(pattern),
                Lead.email.ilike(pattern),
                Lead.phone.ilike(pattern),
                Lead.company_name.ilike(pattern),
            )
        )
    if status_filter:
        base_filter.append(Lead.status == status_filter)
    if source:
        base_filter.append(Lead.source == source)
    if assigned_to:
        base_filter.append(Lead.assigned_to == assigned_to)
    if date_from:
        base_filter.append(func.date(Lead.created_at) >= date_from)
    if date_to:
        base_filter.append(func.date(Lead.created_at) <= date_to)

    count_result = await db.execute(
        select(func.count(Lead.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Lead)
        .where(*base_filter)
        .order_by(Lead.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    leads = result.scalars().all()

    return LeadListResponse(
        items=[LeadResponse.model_validate(l) for l in leads],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=LeadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new lead",
)
async def create_lead(
    payload: CreateLeadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadResponse:
    if payload.source not in VALID_SOURCES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid source. Must be one of: {', '.join(VALID_SOURCES)}",
        )
    if payload.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}",
        )

    lead = Lead(
        **payload.model_dump(exclude_unset=True),
        company_id=current_user.company_id,
        created_by=current_user.id,
    )
    db.add(lead)
    await db.commit()
    await db.refresh(lead)
    return LeadResponse.model_validate(lead)


@router.get(
    "/{lead_id}",
    response_model=LeadResponse,
    summary="Get lead detail",
)
async def get_lead(
    lead_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadResponse:
    lead = await _get_lead_or_404(db, lead_id, current_user.company_id)
    return LeadResponse.model_validate(lead)


@router.put(
    "/{lead_id}",
    response_model=LeadResponse,
    summary="Update a lead",
)
async def update_lead(
    lead_id: UUID,
    payload: UpdateLeadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadResponse:
    lead = await _get_lead_or_404(db, lead_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    if "source" in update_data and update_data["source"] not in VALID_SOURCES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid source. Must be one of: {', '.join(VALID_SOURCES)}",
        )
    if "status" in update_data and update_data["status"] not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}",
        )

    for field, value in update_data.items():
        setattr(lead, field, value)

    await db.commit()
    await db.refresh(lead)
    return LeadResponse.model_validate(lead)


@router.delete(
    "/{lead_id}",
    response_model=MessageResponse,
    summary="Soft-delete a lead",
)
async def delete_lead(
    lead_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    lead = await _get_lead_or_404(db, lead_id, current_user.company_id)
    lead.is_deleted = True
    await db.commit()
    return MessageResponse(message="Lead deleted successfully.")


@router.post(
    "/{lead_id}/convert",
    response_model=LeadResponse,
    summary="Convert a lead to a client",
)
async def convert_lead(
    lead_id: UUID,
    payload: ConvertLeadRequest = ConvertLeadRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeadResponse:
    """Convert a lead into a Client record. Updates the lead status to 'won'
    and stores the new client ID in converted_to_client_id."""
    lead = await _get_lead_or_404(db, lead_id, current_user.company_id)

    if lead.converted_to_client_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lead has already been converted to a client.",
        )

    # Create Client from lead data
    client = Client(
        company_id=current_user.company_id,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        company_name=lead.company_name,
        billing_address=payload.billing_address,
        shipping_address=payload.shipping_address,
        gst_number=payload.gst_number,
        pan_number=payload.pan_number,
        notes=f"Converted from lead. Original notes: {lead.notes or ''}",
    )
    db.add(client)
    await db.flush()

    lead.converted_to_client_id = client.id
    lead.status = "won"

    await db.commit()
    await db.refresh(lead)
    return LeadResponse.model_validate(lead)
