"""
Team management routes for listing, inviting, role changes, and removal of users.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_password_hash, generate_invite_token
from app.models.user import User
from app.services.notifications.notification_service import NotificationService as EmailService

router = APIRouter(prefix="/users", tags=["Users"])

VALID_ROLES = {"owner", "admin", "accountant", "viewer"}


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    items: List[UserResponse]
    total: int


class InviteUserRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    role: str = Field(..., pattern=r"^(admin|accountant|viewer)$")


class ChangeRoleRequest(BaseModel):
    role: str = Field(..., pattern=r"^(admin|accountant|viewer)$")


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_owner_or_admin(user: User) -> None:
    if user.role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=UserListResponse,
    summary="List team members",
)
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    """Return a paginated list of users belonging to the current company."""
    company_id = current_user.company_id
    offset = (page - 1) * page_size

    count_result = await db.execute(
        select(func.count(User.id)).where(
            User.company_id == company_id,
            User.is_active == True,
        )
    )
    total = count_result.scalar()

    result = await db.execute(
        select(User)
        .where(User.company_id == company_id, User.is_active == True)
        .order_by(User.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    users = result.scalars().all()

    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
    )


@router.post(
    "/invite",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a new team member",
)
async def invite_user(
    payload: InviteUserRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Invite a user to the company. Creates an inactive account and sends an
    invitation email with a setup link.
    """
    _require_owner_or_admin(current_user)

    existing = await db.execute(
        select(User).where(User.email == payload.email)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    invite_token = generate_invite_token()

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(invite_token),
        role=payload.role,
        company_id=current_user.company_id,
        is_active=False,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    background_tasks.add_task(
        EmailService.send_invite_email,
        recipient=payload.email,
        name=payload.full_name,
        inviter_name=current_user.full_name,
        invite_token=invite_token,
    )

    return MessageResponse(message=f"Invitation sent to {payload.email}.")


@router.put(
    "/{user_id}/role",
    response_model=UserResponse,
    summary="Change a team member's role",
)
async def change_role(
    user_id: UUID,
    payload: ChangeRoleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Change the role of an existing team member. Cannot change the owner's role."""
    _require_owner_or_admin(current_user)

    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.company_id == current_user.company_id,
        )
    )
    target_user = result.scalar_one_or_none()

    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target_user.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change the owner's role.",
        )

    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role.",
        )

    target_user.role = payload.role
    await db.commit()
    await db.refresh(target_user)

    return UserResponse.model_validate(target_user)


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Remove a team member",
)
async def remove_user(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Deactivate a team member. The company owner cannot be removed."""
    _require_owner_or_admin(current_user)

    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.company_id == current_user.company_id,
        )
    )
    target_user = result.scalar_one_or_none()

    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target_user.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the company owner.",
        )

    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove yourself.",
        )

    target_user.is_active = False
    await db.commit()

    return MessageResponse(message="User has been removed from the team.")
