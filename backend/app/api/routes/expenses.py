"""
Expense CRUD routes with search, filtering, pagination, and summary endpoint.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.expense import Expense
from app.models.user import User

router = APIRouter(prefix="/expenses", tags=["Expenses"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreateExpenseRequest(BaseModel):
    category: str = Field(..., max_length=50)
    description: str = Field(..., min_length=1)
    amount: Decimal = Field(..., ge=0)
    expense_date: date
    payment_method: str = Field(..., max_length=20)
    reference_number: Optional[str] = Field(None, max_length=100)
    vendor_name: Optional[str] = Field(None, max_length=200)
    receipt_url: Optional[str] = None
    notes: Optional[str] = None
    is_recurring: bool = False
    recurring_interval: Optional[str] = Field(None, max_length=20)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)
    is_deductible: bool = True


class UpdateExpenseRequest(BaseModel):
    category: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = Field(None, min_length=1)
    amount: Optional[Decimal] = Field(None, ge=0)
    expense_date: Optional[date] = None
    payment_method: Optional[str] = Field(None, max_length=20)
    reference_number: Optional[str] = Field(None, max_length=100)
    vendor_name: Optional[str] = Field(None, max_length=200)
    receipt_url: Optional[str] = None
    notes: Optional[str] = None
    is_recurring: Optional[bool] = None
    recurring_interval: Optional[str] = Field(None, max_length=20)
    tax_amount: Optional[Decimal] = Field(None, ge=0)
    is_deductible: Optional[bool] = None


class ExpenseResponse(BaseModel):
    id: UUID
    category: str
    description: str
    amount: Decimal
    expense_date: date
    payment_method: str
    reference_number: Optional[str] = None
    vendor_name: Optional[str] = None
    receipt_url: Optional[str] = None
    notes: Optional[str] = None
    is_recurring: bool
    recurring_interval: Optional[str] = None
    tax_amount: Decimal
    is_deductible: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ExpenseListResponse(BaseModel):
    items: List[ExpenseResponse]
    total: int
    page: int
    page_size: int


class CategorySummary(BaseModel):
    category: str
    total: Decimal


class ExpenseSummaryResponse(BaseModel):
    total_expenses: Decimal
    by_category: List[CategorySummary]


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_expense_or_404(
    db: AsyncSession, expense_id: UUID, company_id: UUID
) -> Expense:
    result = await db.execute(
        select(Expense).where(
            Expense.id == expense_id,
            Expense.company_id == company_id,
            Expense.is_deleted == False,
        )
    )
    expense = result.scalar_one_or_none()
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found.",
        )
    return expense


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=ExpenseListResponse,
    summary="List expenses with filters and pagination",
)
async def list_expenses(
    category: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    payment_method: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseListResponse:
    company_id = current_user.company_id
    base_filter = [
        Expense.company_id == company_id,
        Expense.is_deleted == False,
    ]

    if category:
        base_filter.append(Expense.category == category)
    if date_from:
        base_filter.append(Expense.expense_date >= date_from)
    if date_to:
        base_filter.append(Expense.expense_date <= date_to)
    if payment_method:
        base_filter.append(Expense.payment_method == payment_method)

    count_result = await db.execute(
        select(func.count(Expense.id)).where(*base_filter)
    )
    total = count_result.scalar()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Expense)
        .where(*base_filter)
        .order_by(Expense.expense_date.desc())
        .offset(offset)
        .limit(page_size)
    )
    expenses = result.scalars().all()

    return ExpenseListResponse(
        items=[ExpenseResponse.model_validate(e) for e in expenses],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/summary",
    response_model=ExpenseSummaryResponse,
    summary="Get expense summary by category for a date range",
)
async def get_expense_summary(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseSummaryResponse:
    company_id = current_user.company_id
    base_filter = [
        Expense.company_id == company_id,
        Expense.is_deleted == False,
    ]

    if date_from:
        base_filter.append(Expense.expense_date >= date_from)
    if date_to:
        base_filter.append(Expense.expense_date <= date_to)

    # Total
    total_result = await db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(*base_filter)
    )
    total_expenses = total_result.scalar()

    # By category
    cat_result = await db.execute(
        select(
            Expense.category,
            func.sum(Expense.amount).label("total"),
        )
        .where(*base_filter)
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
    )
    by_category = [
        CategorySummary(category=row.category, total=row.total)
        for row in cat_result.all()
    ]

    return ExpenseSummaryResponse(
        total_expenses=total_expenses,
        by_category=by_category,
    )


@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new expense",
)
async def create_expense(
    payload: CreateExpenseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    expense = Expense(
        **payload.model_dump(),
        company_id=current_user.company_id,
        created_by=current_user.id,
    )
    db.add(expense)
    await db.commit()
    await db.refresh(expense)
    return ExpenseResponse.model_validate(expense)


@router.get(
    "/{expense_id}",
    response_model=ExpenseResponse,
    summary="Get expense detail",
)
async def get_expense(
    expense_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    expense = await _get_expense_or_404(db, expense_id, current_user.company_id)
    return ExpenseResponse.model_validate(expense)


@router.put(
    "/{expense_id}",
    response_model=ExpenseResponse,
    summary="Update an expense",
)
async def update_expense(
    expense_id: UUID,
    payload: UpdateExpenseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    expense = await _get_expense_or_404(db, expense_id, current_user.company_id)
    update_data = payload.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update.",
        )

    for field, value in update_data.items():
        setattr(expense, field, value)

    await db.commit()
    await db.refresh(expense)
    return ExpenseResponse.model_validate(expense)


@router.delete(
    "/{expense_id}",
    response_model=MessageResponse,
    summary="Soft-delete an expense",
)
async def delete_expense(
    expense_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    expense = await _get_expense_or_404(db, expense_id, current_user.company_id)
    expense.is_deleted = True
    await db.commit()
    return MessageResponse(message="Expense deleted successfully.")
