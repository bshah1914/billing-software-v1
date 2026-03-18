"""
Reporting routes for revenue analysis, outstanding summaries, GST, P&L, and aging reports.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment
from app.models.user import User

router = APIRouter(prefix="/reports", tags=["Reports"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RevenuePeriod(BaseModel):
    period: str
    revenue: Decimal
    payment_count: int


class RevenueReportResponse(BaseModel):
    periods: List[RevenuePeriod]
    total_revenue: Decimal
    start_date: date
    end_date: date


class OutstandingInvoice(BaseModel):
    id: UUID
    invoice_number: str
    client_name: str
    total_amount: Decimal
    balance_due: Decimal
    due_date: date
    days_overdue: int


class OutstandingReportResponse(BaseModel):
    invoices: List[OutstandingInvoice]
    total_outstanding: Decimal
    total_overdue: Decimal
    count: int


class ClientRevenue(BaseModel):
    client_id: UUID
    client_name: str
    total_revenue: Decimal
    invoice_count: int
    outstanding: Decimal


class ClientRevenueReportResponse(BaseModel):
    clients: List[ClientRevenue]
    total_revenue: Decimal


class GSTEntry(BaseModel):
    tax_rate: Decimal
    taxable_amount: Decimal
    tax_amount: Decimal
    invoice_count: int


class GSTSummaryResponse(BaseModel):
    entries: List[GSTEntry]
    total_taxable: Decimal
    total_tax: Decimal
    period_start: date
    period_end: date


class ProfitLossLine(BaseModel):
    category: str
    amount: Decimal


class ProfitLossResponse(BaseModel):
    revenue: Decimal
    expenses: Decimal
    net_profit: Decimal
    lines: List[ProfitLossLine]
    period_start: date
    period_end: date


class AgingBucket(BaseModel):
    label: str
    amount: Decimal
    count: int


class AgingReportResponse(BaseModel):
    buckets: List[AgingBucket]
    total_outstanding: Decimal


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/revenue",
    response_model=RevenueReportResponse,
    summary="Revenue by period",
)
async def revenue_report(
    period: str = Query("monthly", pattern=r"^(monthly|quarterly|yearly)$"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RevenueReportResponse:
    """Aggregate revenue by month, quarter, or year within the given date range."""
    company_id = current_user.company_id
    today = date.today()

    if start_date is None:
        start_date = today.replace(month=1, day=1)
    if end_date is None:
        end_date = today

    filters = [
        Payment.company_id == company_id,
        Payment.payment_date >= start_date,
        Payment.payment_date <= end_date,
    ]

    if period == "monthly":
        period_expr = func.to_char(Payment.payment_date, "YYYY-MM")
    elif period == "quarterly":
        period_expr = func.concat(
            extract("year", Payment.payment_date),
            "-Q",
            func.ceil(extract("month", Payment.payment_date) / 3),
        )
    else:
        period_expr = func.to_char(Payment.payment_date, "YYYY")

    result = await db.execute(
        select(
            period_expr.label("period"),
            func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
            func.count(Payment.id).label("payment_count"),
        )
        .where(*filters)
        .group_by(period_expr)
        .order_by(period_expr)
    )
    rows = result.all()

    periods = [
        RevenuePeriod(period=row.period, revenue=row.revenue, payment_count=row.payment_count)
        for row in rows
    ]
    total_revenue = sum(p.revenue for p in periods)

    return RevenueReportResponse(
        periods=periods,
        total_revenue=total_revenue,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/outstanding",
    response_model=OutstandingReportResponse,
    summary="Outstanding invoices summary",
)
async def outstanding_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OutstandingReportResponse:
    """Return all outstanding invoices with days-overdue calculations."""
    company_id = current_user.company_id
    today = date.today()

    result = await db.execute(
        select(Invoice, Client.name.label("client_name"))
        .join(Client, Invoice.client_id == Client.id)
        .where(
            Invoice.company_id == company_id,
            Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            Invoice.is_deleted == False,
        )
        .order_by(Invoice.due_date.asc())
    )
    rows = result.all()

    invoices: List[OutstandingInvoice] = []
    total_outstanding = Decimal("0")
    total_overdue = Decimal("0")

    for invoice, client_name in rows:
        days_overdue = max(0, (today - invoice.due_date).days)
        invoices.append(
            OutstandingInvoice(
                id=invoice.id,
                invoice_number=invoice.invoice_number,
                client_name=client_name,
                total_amount=invoice.total_amount,
                balance_due=invoice.balance_due,
                due_date=invoice.due_date,
                days_overdue=days_overdue,
            )
        )
        total_outstanding += invoice.balance_due
        if days_overdue > 0:
            total_overdue += invoice.balance_due

    return OutstandingReportResponse(
        invoices=invoices,
        total_outstanding=total_outstanding,
        total_overdue=total_overdue,
        count=len(invoices),
    )


@router.get(
    "/client-revenue",
    response_model=ClientRevenueReportResponse,
    summary="Revenue by client",
)
async def client_revenue_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientRevenueReportResponse:
    """Aggregate revenue and outstanding amounts per client."""
    company_id = current_user.company_id
    today = date.today()
    if start_date is None:
        start_date = today.replace(month=1, day=1)
    if end_date is None:
        end_date = today

    # Revenue per client from payments
    revenue_result = await db.execute(
        select(
            Payment.client_id,
            func.coalesce(func.sum(Payment.amount), 0).label("total_revenue"),
        )
        .where(
            Payment.company_id == company_id,
            Payment.payment_date >= start_date,
            Payment.payment_date <= end_date,
        )
        .group_by(Payment.client_id)
    )
    revenue_map = {row.client_id: row.total_revenue for row in revenue_result.all()}

    # Outstanding per client
    outstanding_result = await db.execute(
        select(
            Invoice.client_id,
            func.coalesce(func.sum(Invoice.balance_due), 0).label("outstanding"),
            func.count(Invoice.id).label("invoice_count"),
        )
        .where(
            Invoice.company_id == company_id,
            Invoice.is_deleted == False,
        )
        .group_by(Invoice.client_id)
    )
    outstanding_map = {}
    count_map = {}
    for row in outstanding_result.all():
        outstanding_map[row.client_id] = row.outstanding
        count_map[row.client_id] = row.invoice_count

    all_client_ids = set(revenue_map.keys()) | set(outstanding_map.keys())

    if not all_client_ids:
        return ClientRevenueReportResponse(clients=[], total_revenue=Decimal("0"))

    clients_result = await db.execute(
        select(Client).where(
            Client.id.in_(all_client_ids),
            Client.company_id == company_id,
        )
    )
    clients_db = {c.id: c for c in clients_result.scalars().all()}

    clients: List[ClientRevenue] = []
    total_revenue = Decimal("0")

    for cid in all_client_ids:
        c = clients_db.get(cid)
        if c is None:
            continue
        rev = revenue_map.get(cid, Decimal("0"))
        total_revenue += rev
        clients.append(
            ClientRevenue(
                client_id=cid,
                client_name=c.name,
                total_revenue=rev,
                invoice_count=count_map.get(cid, 0),
                outstanding=outstanding_map.get(cid, Decimal("0")),
            )
        )

    clients.sort(key=lambda x: x.total_revenue, reverse=True)

    return ClientRevenueReportResponse(
        clients=clients,
        total_revenue=total_revenue,
    )


@router.get(
    "/gst-summary",
    response_model=GSTSummaryResponse,
    summary="GST summary for tax filing",
)
async def gst_summary_report(
    start_date: date = Query(...),
    end_date: date = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GSTSummaryResponse:
    """Aggregate taxable amounts and tax collected grouped by tax rate for the period."""
    company_id = current_user.company_id

    result = await db.execute(
        select(
            InvoiceItem.tax_rate,
            func.sum(
                InvoiceItem.quantity * InvoiceItem.unit_price
                - InvoiceItem.quantity * InvoiceItem.unit_price * InvoiceItem.discount_percent / 100
            ).label("taxable_amount"),
            func.sum(
                (InvoiceItem.quantity * InvoiceItem.unit_price
                 - InvoiceItem.quantity * InvoiceItem.unit_price * InvoiceItem.discount_percent / 100)
                * InvoiceItem.tax_rate / 100
            ).label("tax_amount"),
            func.count(func.distinct(Invoice.id)).label("invoice_count"),
        )
        .join(Invoice, InvoiceItem.invoice_id == Invoice.id)
        .where(
            Invoice.company_id == company_id,
            Invoice.issue_date >= start_date,
            Invoice.issue_date <= end_date,
            Invoice.is_deleted == False,
            Invoice.status != "draft",
        )
        .group_by(InvoiceItem.tax_rate)
        .order_by(InvoiceItem.tax_rate)
    )
    rows = result.all()

    entries = []
    total_taxable = Decimal("0")
    total_tax = Decimal("0")

    for row in rows:
        taxable = Decimal(str(row.taxable_amount or 0)).quantize(Decimal("0.01"))
        tax = Decimal(str(row.tax_amount or 0)).quantize(Decimal("0.01"))
        entries.append(
            GSTEntry(
                tax_rate=row.tax_rate,
                taxable_amount=taxable,
                tax_amount=tax,
                invoice_count=row.invoice_count,
            )
        )
        total_taxable += taxable
        total_tax += tax

    return GSTSummaryResponse(
        entries=entries,
        total_taxable=total_taxable,
        total_tax=total_tax,
        period_start=start_date,
        period_end=end_date,
    )


@router.get(
    "/profit-loss",
    response_model=ProfitLossResponse,
    summary="Profit & Loss statement",
)
async def profit_loss_report(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfitLossResponse:
    """
    Generate a simplified P&L statement. Revenue is derived from payments received;
    expenses are not tracked in this billing platform, so a placeholder is included.
    """
    company_id = current_user.company_id
    today = date.today()
    if start_date is None:
        start_date = today.replace(month=1, day=1)
    if end_date is None:
        end_date = today

    # Revenue
    rev_result = await db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.company_id == company_id,
            Payment.payment_date >= start_date,
            Payment.payment_date <= end_date,
        )
    )
    revenue = rev_result.scalar()

    # Tax collected (part of invoiced amount, not additional revenue)
    tax_result = await db.execute(
        select(func.coalesce(func.sum(Invoice.tax_amount), 0)).where(
            Invoice.company_id == company_id,
            Invoice.issue_date >= start_date,
            Invoice.issue_date <= end_date,
            Invoice.is_deleted == False,
            Invoice.status != "draft",
        )
    )
    tax_collected = tax_result.scalar()

    lines = [
        ProfitLossLine(category="Gross Revenue", amount=revenue),
        ProfitLossLine(category="Tax Collected", amount=tax_collected),
        ProfitLossLine(category="Net Revenue (excl. tax)", amount=revenue - tax_collected),
    ]

    # Expenses would come from an expenses table if available; for now we report zero.
    expenses = Decimal("0")
    net_profit = revenue - expenses

    return ProfitLossResponse(
        revenue=revenue,
        expenses=expenses,
        net_profit=net_profit,
        lines=lines,
        period_start=start_date,
        period_end=end_date,
    )


@router.get(
    "/aging",
    response_model=AgingReportResponse,
    summary="Invoice aging report",
)
async def aging_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AgingReportResponse:
    """
    Classify outstanding invoices into aging buckets:
    Current, 1-30 days, 31-60 days, 61-90 days, 90+ days.
    """
    company_id = current_user.company_id
    today = date.today()

    result = await db.execute(
        select(Invoice).where(
            Invoice.company_id == company_id,
            Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            Invoice.is_deleted == False,
        )
    )
    invoices = result.scalars().all()

    buckets_config = [
        ("Current", 0, 0),
        ("1-30 days", 1, 30),
        ("31-60 days", 31, 60),
        ("61-90 days", 61, 90),
        ("90+ days", 91, 999999),
    ]

    bucket_amounts = {label: Decimal("0") for label, _, _ in buckets_config}
    bucket_counts = {label: 0 for label, _, _ in buckets_config}
    total_outstanding = Decimal("0")

    for inv in invoices:
        days_overdue = max(0, (today - inv.due_date).days)
        total_outstanding += inv.balance_due

        for label, low, high in buckets_config:
            if low <= days_overdue <= high:
                bucket_amounts[label] += inv.balance_due
                bucket_counts[label] += 1
                break

    buckets = [
        AgingBucket(label=label, amount=bucket_amounts[label], count=bucket_counts[label])
        for label, _, _ in buckets_config
    ]

    return AgingReportResponse(
        buckets=buckets,
        total_outstanding=total_outstanding,
    )
