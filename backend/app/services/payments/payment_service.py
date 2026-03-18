"""Payment service – recording, listing, and managing payments."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invoice import Invoice
from app.models.payment import Payment


class PaymentService:
    """Manages payment lifecycle and invoice status updates."""

    # ------------------------------------------------------------------
    # Record payment
    # ------------------------------------------------------------------
    @staticmethod
    async def record_payment(
        db: AsyncSession, company_id: int, data: Dict[str, Any]
    ) -> Payment:
        """Record a payment and update the related invoice status.

        ``data`` keys: invoice_id, amount, payment_date, payment_method,
        reference_number (optional), notes (optional).
        """
        invoice_id = data["invoice_id"]

        # Fetch and validate invoice
        result = await db.execute(
            select(Invoice).where(
                Invoice.id == invoice_id,
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
            )
        )
        invoice = result.scalars().first()
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        amount = Decimal(str(data["amount"]))
        if amount <= 0:
            raise HTTPException(status_code=400, detail="Payment amount must be positive.")

        current_due = Decimal(str(invoice.amount_due or invoice.total_amount))
        if amount > current_due:
            raise HTTPException(
                status_code=400,
                detail=f"Payment amount ({amount}) exceeds amount due ({current_due}).",
            )

        payment = Payment(
            company_id=company_id,
            invoice_id=invoice_id,
            amount=float(amount),
            payment_date=data.get("payment_date", datetime.now(timezone.utc).date()),
            payment_method=data.get("payment_method", "bank_transfer"),
            reference_number=data.get("reference_number"),
            notes=data.get("notes"),
        )
        db.add(payment)

        # Update invoice totals
        new_paid = Decimal(str(invoice.amount_paid or 0)) + amount
        new_due = Decimal(str(invoice.total_amount)) - new_paid
        invoice.amount_paid = float(new_paid)
        invoice.amount_due = float(max(new_due, Decimal("0")))

        if new_due <= 0:
            invoice.status = "paid"
            invoice.paid_at = datetime.now(timezone.utc)
        elif new_paid > 0:
            invoice.status = "partially_paid"

        await db.commit()
        await db.refresh(payment)
        return payment

    # ------------------------------------------------------------------
    # List payments
    # ------------------------------------------------------------------
    @staticmethod
    async def list_payments(
        db: AsyncSession,
        company_id: int,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """List payments with pagination and optional filters."""
        filters = filters or {}
        page = int(filters.get("page", 1))
        per_page = min(int(filters.get("per_page", 20)), 100)
        offset = (page - 1) * per_page

        base = select(Payment).where(Payment.company_id == company_id)

        if filters.get("invoice_id"):
            base = base.where(Payment.invoice_id == int(filters["invoice_id"]))
        if filters.get("payment_method"):
            base = base.where(Payment.payment_method == filters["payment_method"])
        if filters.get("from_date"):
            base = base.where(Payment.payment_date >= filters["from_date"])
        if filters.get("to_date"):
            base = base.where(Payment.payment_date <= filters["to_date"])

        count_q = select(func.count()).select_from(base.subquery())
        total = (await db.execute(count_q)).scalar() or 0

        query = base.order_by(Payment.created_at.desc()).offset(offset).limit(per_page)
        result = await db.execute(query)
        payments = result.scalars().all()

        return {
            "payments": payments,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        }

    # ------------------------------------------------------------------
    # Get single
    # ------------------------------------------------------------------
    @staticmethod
    async def get_payment(
        db: AsyncSession, company_id: int, payment_id: int
    ) -> Payment:
        result = await db.execute(
            select(Payment).where(
                Payment.id == payment_id,
                Payment.company_id == company_id,
            )
        )
        payment = result.scalars().first()
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found.")
        return payment

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    @staticmethod
    async def update_payment(
        db: AsyncSession,
        company_id: int,
        payment_id: int,
        data: Dict[str, Any],
    ) -> Payment:
        """Update payment metadata (not amount – delete and re-record for that)."""
        payment = await PaymentService.get_payment(db, company_id, payment_id)

        for field in ("payment_date", "payment_method", "reference_number", "notes"):
            if field in data:
                setattr(payment, field, data[field])

        # If amount changed, recalculate invoice totals
        if "amount" in data:
            old_amount = Decimal(str(payment.amount))
            new_amount = Decimal(str(data["amount"]))
            if new_amount <= 0:
                raise HTTPException(status_code=400, detail="Payment amount must be positive.")

            diff = new_amount - old_amount
            payment.amount = float(new_amount)

            # Update invoice
            inv_result = await db.execute(
                select(Invoice).where(
                    Invoice.id == payment.invoice_id,
                    Invoice.company_id == company_id,
                )
            )
            invoice = inv_result.scalars().first()
            if invoice:
                new_paid = Decimal(str(invoice.amount_paid or 0)) + diff
                new_due = Decimal(str(invoice.total_amount)) - new_paid
                if new_due < 0:
                    raise HTTPException(
                        status_code=400,
                        detail="New amount would result in overpayment.",
                    )
                invoice.amount_paid = float(new_paid)
                invoice.amount_due = float(new_due)

                if new_due <= 0:
                    invoice.status = "paid"
                elif new_paid > 0:
                    invoice.status = "partially_paid"
                else:
                    invoice.status = "sent"

        await db.commit()
        await db.refresh(payment)
        return payment

    # ------------------------------------------------------------------
    # Delete
    # ------------------------------------------------------------------
    @staticmethod
    async def delete_payment(
        db: AsyncSession, company_id: int, payment_id: int
    ) -> Dict[str, str]:
        """Delete a payment and reverse the invoice totals."""
        payment = await PaymentService.get_payment(db, company_id, payment_id)

        # Reverse on invoice
        inv_result = await db.execute(
            select(Invoice).where(
                Invoice.id == payment.invoice_id,
                Invoice.company_id == company_id,
            )
        )
        invoice = inv_result.scalars().first()
        if invoice:
            removed = Decimal(str(payment.amount))
            new_paid = max(Decimal(str(invoice.amount_paid or 0)) - removed, Decimal("0"))
            new_due = Decimal(str(invoice.total_amount)) - new_paid
            invoice.amount_paid = float(new_paid)
            invoice.amount_due = float(new_due)

            if new_paid <= 0:
                invoice.status = "sent"
                invoice.paid_at = None
            elif new_due > 0:
                invoice.status = "partially_paid"

        db.delete(payment)
        await db.commit()
        return {"message": "Payment deleted and invoice updated."}
