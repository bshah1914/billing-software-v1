"""Reporting service – revenue, GST, aging, P&L, and dashboard stats."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, case, extract, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment


class ReportService:
    """Read-only analytics and reporting for company dashboards and filings."""

    # ------------------------------------------------------------------
    # Revenue over time
    # ------------------------------------------------------------------
    @staticmethod
    async def get_revenue_report(
        db: AsyncSession,
        company_id: int,
        period: str = "monthly",
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Dict[str, Any]]:
        """Aggregate revenue (paid amounts) grouped by period.

        ``period``: 'daily', 'weekly', 'monthly', 'quarterly', 'yearly'.
        """
        start_date = start_date or date.today().replace(month=1, day=1)
        end_date = end_date or date.today()

        base = (
            select(Payment)
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Payment.payment_date >= start_date,
                Payment.payment_date <= end_date,
            )
        )

        if period == "daily":
            group_expr = Payment.payment_date
            label_expr = Payment.payment_date.label("period")
        elif period == "weekly":
            group_expr = func.date_trunc("week", Payment.payment_date)
            label_expr = func.date_trunc("week", Payment.payment_date).label("period")
        elif period == "quarterly":
            group_expr = func.date_trunc("quarter", Payment.payment_date)
            label_expr = func.date_trunc("quarter", Payment.payment_date).label("period")
        elif period == "yearly":
            group_expr = extract("year", Payment.payment_date)
            label_expr = extract("year", Payment.payment_date).label("period")
        else:  # monthly
            group_expr = func.date_trunc("month", Payment.payment_date)
            label_expr = func.date_trunc("month", Payment.payment_date).label("period")

        query = (
            select(
                label_expr,
                func.sum(Payment.amount).label("revenue"),
                func.count(Payment.id).label("payment_count"),
            )
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Payment.payment_date >= start_date,
                Payment.payment_date <= end_date,
            )
            .group_by(group_expr)
            .order_by(group_expr)
        )

        result = await db.execute(query)
        rows = result.all()

        return [
            {
                "period": str(row.period),
                "revenue": float(row.revenue),
                "payment_count": row.payment_count,
            }
            for row in rows
        ]

    # ------------------------------------------------------------------
    # Outstanding invoices
    # ------------------------------------------------------------------
    @staticmethod
    async def get_outstanding_report(
        db: AsyncSession, company_id: int
    ) -> Dict[str, Any]:
        """Summary and list of unpaid / partially paid invoices."""
        query = (
            select(Invoice)
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            )
            .order_by(Invoice.due_date.asc())
        )
        result = await db.execute(query)
        invoices = result.scalars().all()

        total_outstanding = sum(float(inv.amount_due or 0) for inv in invoices)
        overdue = [inv for inv in invoices if inv.due_date and inv.due_date < date.today()]
        total_overdue = sum(float(inv.amount_due or 0) for inv in overdue)

        return {
            "total_outstanding": total_outstanding,
            "total_overdue": total_overdue,
            "outstanding_count": len(invoices),
            "overdue_count": len(overdue),
            "invoices": invoices,
        }

    # ------------------------------------------------------------------
    # Revenue by client
    # ------------------------------------------------------------------
    @staticmethod
    async def get_client_revenue_report(
        db: AsyncSession, company_id: int
    ) -> List[Dict[str, Any]]:
        """Revenue breakdown by client."""
        query = (
            select(
                Client.id,
                Client.name,
                func.count(Invoice.id).label("invoice_count"),
                func.coalesce(func.sum(Invoice.total_amount), 0).label("total_billed"),
                func.coalesce(func.sum(Invoice.amount_paid), 0).label("total_paid"),
                func.coalesce(func.sum(Invoice.amount_due), 0).label("total_outstanding"),
            )
            .join(Invoice, and_(Invoice.client_id == Client.id, Invoice.is_deleted == False))  # noqa: E712
            .where(Client.company_id == company_id)
            .group_by(Client.id, Client.name)
            .order_by(func.sum(Invoice.total_amount).desc())
        )
        result = await db.execute(query)
        rows = result.all()

        return [
            {
                "client_id": row.id,
                "client_name": row.name,
                "invoice_count": row.invoice_count,
                "total_billed": float(row.total_billed),
                "total_paid": float(row.total_paid),
                "total_outstanding": float(row.total_outstanding),
            }
            for row in rows
        ]

    # ------------------------------------------------------------------
    # GST summary for filing
    # ------------------------------------------------------------------
    @staticmethod
    async def get_gst_summary(
        db: AsyncSession,
        company_id: int,
        start_date: date,
        end_date: date,
    ) -> Dict[str, Any]:
        """GST summary suitable for GSTR-1 / GSTR-3B filing."""
        query = (
            select(
                func.count(Invoice.id).label("invoice_count"),
                func.coalesce(func.sum(Invoice.subtotal), 0).label("total_taxable"),
                func.coalesce(func.sum(Invoice.total_cgst), 0).label("total_cgst"),
                func.coalesce(func.sum(Invoice.total_sgst), 0).label("total_sgst"),
                func.coalesce(func.sum(Invoice.total_igst), 0).label("total_igst"),
                func.coalesce(func.sum(Invoice.total_tax), 0).label("total_tax"),
                func.coalesce(func.sum(Invoice.total_amount), 0).label("total_amount"),
            )
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.issue_date >= start_date,
                Invoice.issue_date <= end_date,
                Invoice.status != "draft",
            )
        )
        result = await db.execute(query)
        row = result.first()

        # Breakdown by GST rate
        rate_query = (
            select(
                InvoiceItem.gst_rate,
                func.coalesce(func.sum(InvoiceItem.taxable_amount), 0).label("taxable"),
                func.coalesce(func.sum(InvoiceItem.cgst), 0).label("cgst"),
                func.coalesce(func.sum(InvoiceItem.sgst), 0).label("sgst"),
                func.coalesce(func.sum(InvoiceItem.igst), 0).label("igst"),
            )
            .join(Invoice, InvoiceItem.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.issue_date >= start_date,
                Invoice.issue_date <= end_date,
                Invoice.status != "draft",
            )
            .group_by(InvoiceItem.gst_rate)
            .order_by(InvoiceItem.gst_rate)
        )
        rate_result = await db.execute(rate_query)
        rate_rows = rate_result.all()

        return {
            "period": {"start": str(start_date), "end": str(end_date)},
            "summary": {
                "invoice_count": row.invoice_count if row else 0,
                "total_taxable": float(row.total_taxable) if row else 0,
                "total_cgst": float(row.total_cgst) if row else 0,
                "total_sgst": float(row.total_sgst) if row else 0,
                "total_igst": float(row.total_igst) if row else 0,
                "total_tax": float(row.total_tax) if row else 0,
                "total_amount": float(row.total_amount) if row else 0,
            },
            "by_rate": [
                {
                    "gst_rate": float(r.gst_rate),
                    "taxable": float(r.taxable),
                    "cgst": float(r.cgst),
                    "sgst": float(r.sgst),
                    "igst": float(r.igst),
                }
                for r in rate_rows
            ],
        }

    # ------------------------------------------------------------------
    # Profit & Loss
    # ------------------------------------------------------------------
    @staticmethod
    async def get_profit_loss(
        db: AsyncSession,
        company_id: int,
        start_date: date,
        end_date: date,
    ) -> Dict[str, Any]:
        """Simple P&L based on invoiced revenue and payments received."""
        # Revenue (invoiced)
        inv_result = await db.execute(
            select(
                func.coalesce(func.sum(Invoice.total_amount), 0).label("total_invoiced"),
                func.coalesce(func.sum(Invoice.subtotal), 0).label("total_subtotal"),
                func.coalesce(func.sum(Invoice.total_tax), 0).label("total_tax"),
            ).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.issue_date >= start_date,
                Invoice.issue_date <= end_date,
                Invoice.status != "draft",
            )
        )
        inv_row = inv_result.first()

        # Cash collected
        pay_result = await db.execute(
            select(
                func.coalesce(func.sum(Payment.amount), 0).label("total_collected"),
            )
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Payment.payment_date >= start_date,
                Payment.payment_date <= end_date,
            )
        )
        pay_row = pay_result.first()

        # Monthly breakdown
        monthly_query = (
            select(
                func.date_trunc("month", Invoice.issue_date).label("month"),
                func.coalesce(func.sum(Invoice.subtotal), 0).label("revenue"),
                func.coalesce(func.sum(Invoice.total_tax), 0).label("tax"),
            )
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.issue_date >= start_date,
                Invoice.issue_date <= end_date,
                Invoice.status != "draft",
            )
            .group_by(func.date_trunc("month", Invoice.issue_date))
            .order_by(func.date_trunc("month", Invoice.issue_date))
        )
        monthly_result = await db.execute(monthly_query)
        monthly_rows = monthly_result.all()

        return {
            "period": {"start": str(start_date), "end": str(end_date)},
            "total_invoiced": float(inv_row.total_invoiced) if inv_row else 0,
            "total_revenue": float(inv_row.total_subtotal) if inv_row else 0,
            "total_tax_collected": float(inv_row.total_tax) if inv_row else 0,
            "total_cash_collected": float(pay_row.total_collected) if pay_row else 0,
            "monthly_breakdown": [
                {
                    "month": str(r.month),
                    "revenue": float(r.revenue),
                    "tax": float(r.tax),
                }
                for r in monthly_rows
            ],
        }

    # ------------------------------------------------------------------
    # Aging report
    # ------------------------------------------------------------------
    @staticmethod
    async def get_aging_report(
        db: AsyncSession, company_id: int
    ) -> Dict[str, Any]:
        """Invoice aging buckets: current, 1-30, 31-60, 61-90, 90+ days."""
        today = date.today()

        result = await db.execute(
            select(Invoice).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
                Invoice.amount_due > 0,
            )
        )
        invoices = result.scalars().all()

        buckets: Dict[str, Dict[str, Any]] = {
            "current": {"label": "Not yet due", "amount": 0.0, "count": 0},
            "1_30": {"label": "1-30 days", "amount": 0.0, "count": 0},
            "31_60": {"label": "31-60 days", "amount": 0.0, "count": 0},
            "61_90": {"label": "61-90 days", "amount": 0.0, "count": 0},
            "90_plus": {"label": "90+ days", "amount": 0.0, "count": 0},
        }

        for inv in invoices:
            if inv.due_date is None or inv.due_date >= today:
                key = "current"
            else:
                days_overdue = (today - inv.due_date).days
                if days_overdue <= 30:
                    key = "1_30"
                elif days_overdue <= 60:
                    key = "31_60"
                elif days_overdue <= 90:
                    key = "61_90"
                else:
                    key = "90_plus"

            buckets[key]["amount"] += float(inv.amount_due or 0)
            buckets[key]["count"] += 1

        total = sum(b["amount"] for b in buckets.values())

        return {"total_outstanding": total, "buckets": buckets}

    # ------------------------------------------------------------------
    # Dashboard stats
    # ------------------------------------------------------------------
    @staticmethod
    async def get_dashboard_stats(
        db: AsyncSession, company_id: int
    ) -> Dict[str, Any]:
        """High-level KPIs for the company dashboard."""
        today = date.today()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)

        # Total invoices
        total_inv = await db.execute(
            select(func.count(Invoice.id)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
            )
        )

        # This month revenue
        month_rev = await db.execute(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Payment.payment_date >= month_start,
            )
        )

        # YTD revenue
        ytd_rev = await db.execute(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.company_id == company_id,
                Payment.payment_date >= year_start,
            )
        )

        # Outstanding
        outstanding = await db.execute(
            select(func.coalesce(func.sum(Invoice.amount_due), 0)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            )
        )

        # Overdue
        overdue = await db.execute(
            select(
                func.count(Invoice.id),
                func.coalesce(func.sum(Invoice.amount_due), 0),
            ).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
                Invoice.due_date < today,
            )
        )
        overdue_row = overdue.first()

        # Client count
        client_count = await db.execute(
            select(func.count(Client.id)).where(
                Client.company_id == company_id,
                Client.is_deleted == False,  # noqa: E712
            )
        )

        return {
            "total_invoices": total_inv.scalar() or 0,
            "month_revenue": float(month_rev.scalar() or 0),
            "ytd_revenue": float(ytd_rev.scalar() or 0),
            "total_outstanding": float(outstanding.scalar() or 0),
            "overdue_count": overdue_row[0] if overdue_row else 0,
            "overdue_amount": float(overdue_row[1]) if overdue_row else 0,
            "total_clients": client_count.scalar() or 0,
        }
