"""Invoice service – creation, updates, tax calculation, recurring billing."""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.client import Client
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment

# GST rates (configurable per company in production)
DEFAULT_GST_RATE = Decimal("18")  # percent
CGST_RATE = DEFAULT_GST_RATE / 2
SGST_RATE = DEFAULT_GST_RATE / 2
IGST_RATE = DEFAULT_GST_RATE


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class InvoiceService:
    """Full lifecycle management of invoices."""

    # ------------------------------------------------------------------
    # Tax calculation
    # ------------------------------------------------------------------
    @staticmethod
    def calculate_invoice_taxes(
        items: List[Dict[str, Any]],
        client_state: Optional[str],
        company_state: Optional[str],
    ) -> Dict[str, Any]:
        """Calculate line totals and GST breakdown (CGST/SGST or IGST).

        Each item dict must have: quantity, unit_price, and optionally
        discount_percent, gst_rate.
        """
        is_intra_state = (
            client_state is not None
            and company_state is not None
            and client_state.strip().lower() == company_state.strip().lower()
        )

        subtotal = Decimal("0")
        total_cgst = Decimal("0")
        total_sgst = Decimal("0")
        total_igst = Decimal("0")
        computed_items: List[Dict[str, Any]] = []

        for item in items:
            qty = Decimal(str(item["quantity"]))
            price = Decimal(str(item["unit_price"]))
            discount_pct = Decimal(str(item.get("discount_percent", 0)))
            gst_rate = Decimal(str(item.get("gst_rate", DEFAULT_GST_RATE)))

            line_total = _quantize(qty * price)
            discount_amount = _quantize(line_total * discount_pct / 100)
            taxable = line_total - discount_amount

            if is_intra_state:
                cgst = _quantize(taxable * (gst_rate / 2) / 100)
                sgst = _quantize(taxable * (gst_rate / 2) / 100)
                igst = Decimal("0")
            else:
                cgst = Decimal("0")
                sgst = Decimal("0")
                igst = _quantize(taxable * gst_rate / 100)

            total_cgst += cgst
            total_sgst += sgst
            total_igst += igst
            subtotal += taxable

            computed_items.append(
                {
                    **item,
                    "line_total": float(line_total),
                    "discount_amount": float(discount_amount),
                    "taxable_amount": float(taxable),
                    "cgst": float(cgst),
                    "sgst": float(sgst),
                    "igst": float(igst),
                }
            )

        total_tax = total_cgst + total_sgst + total_igst
        grand_total = subtotal + total_tax

        return {
            "items": computed_items,
            "subtotal": float(subtotal),
            "total_cgst": float(total_cgst),
            "total_sgst": float(total_sgst),
            "total_igst": float(total_igst),
            "total_tax": float(total_tax),
            "grand_total": float(_quantize(grand_total)),
            "is_intra_state": is_intra_state,
        }

    # ------------------------------------------------------------------
    # Next invoice number
    # ------------------------------------------------------------------
    @staticmethod
    async def get_next_number(db: AsyncSession, company_id: int) -> str:
        """Return the next sequential invoice number for the company (e.g. INV-00042)."""
        result = await db.execute(
            select(func.count(Invoice.id)).where(Invoice.company_id == company_id)
        )
        count = result.scalar() or 0
        return f"INV-{count + 1:05d}"

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------
    @staticmethod
    async def create_invoice(
        db: AsyncSession, company_id: int, data: Dict[str, Any]
    ) -> Invoice:
        """Create an invoice with line items and computed taxes."""
        # Resolve client state for tax calculation
        client_state: Optional[str] = None
        company_state: Optional[str] = data.get("company_state")
        if data.get("client_id"):
            client_result = await db.execute(
                select(Client).where(
                    Client.id == data["client_id"],
                    Client.company_id == company_id,
                )
            )
            client = client_result.scalars().first()
            if client is None:
                raise HTTPException(status_code=404, detail="Client not found.")
            client_state = getattr(client, "state", None)

        raw_items = data.get("items", [])
        taxes = InvoiceService.calculate_invoice_taxes(raw_items, client_state, company_state)

        invoice_number = data.get("invoice_number") or await InvoiceService.get_next_number(
            db, company_id
        )

        invoice = Invoice(
            company_id=company_id,
            client_id=data.get("client_id"),
            invoice_number=invoice_number,
            issue_date=data.get("issue_date", date.today()),
            due_date=data.get("due_date", date.today() + timedelta(days=30)),
            status="draft",
            subtotal=taxes["subtotal"],
            total_cgst=taxes["total_cgst"],
            total_sgst=taxes["total_sgst"],
            total_igst=taxes["total_igst"],
            total_tax=taxes["total_tax"],
            total_amount=taxes["grand_total"],
            amount_paid=0,
            amount_due=taxes["grand_total"],
            notes=data.get("notes"),
            terms=data.get("terms"),
            is_recurring=data.get("is_recurring", False),
            recurring_interval=data.get("recurring_interval"),
            next_recurring_date=data.get("next_recurring_date"),
        )
        db.add(invoice)
        await db.flush()

        for idx, item_data in enumerate(taxes["items"]):
            item = InvoiceItem(
                invoice_id=invoice.id,
                company_id=company_id,
                description=item_data.get("description", ""),
                hsn_code=item_data.get("hsn_code"),
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                discount_percent=item_data.get("discount_percent", 0),
                discount_amount=item_data["discount_amount"],
                taxable_amount=item_data["taxable_amount"],
                gst_rate=item_data.get("gst_rate", float(DEFAULT_GST_RATE)),
                cgst=item_data["cgst"],
                sgst=item_data["sgst"],
                igst=item_data["igst"],
                line_total=item_data["line_total"],
                sort_order=idx,
            )
            db.add(item)

        await db.commit()
        await db.refresh(invoice)
        return invoice

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    @staticmethod
    async def update_invoice(
        db: AsyncSession,
        company_id: int,
        invoice_id: int,
        data: Dict[str, Any],
    ) -> Invoice:
        """Update an existing invoice and recalculate taxes if items changed."""
        result = await db.execute(
            select(Invoice)
            .options(selectinload(Invoice.items))
            .where(Invoice.id == invoice_id, Invoice.company_id == company_id)
        )
        invoice = result.scalars().first()
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        if invoice.status in ("paid", "cancelled"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot update invoice with status '{invoice.status}'.",
            )

        # Scalar fields
        for field in (
            "client_id", "issue_date", "due_date", "notes", "terms",
            "status", "is_recurring", "recurring_interval", "next_recurring_date",
        ):
            if field in data:
                setattr(invoice, field, data[field])

        # Recalculate items if provided
        if "items" in data:
            # Remove existing items
            for existing in invoice.items:
                db.delete(existing)
            await db.flush()

            client_state: Optional[str] = None
            if invoice.client_id:
                cr = await db.execute(
                    select(Client).where(
                        Client.id == invoice.client_id,
                        Client.company_id == company_id,
                    )
                )
                client = cr.scalars().first()
                client_state = getattr(client, "state", None) if client else None

            company_state = data.get("company_state")
            taxes = InvoiceService.calculate_invoice_taxes(
                data["items"], client_state, company_state
            )

            invoice.subtotal = taxes["subtotal"]
            invoice.total_cgst = taxes["total_cgst"]
            invoice.total_sgst = taxes["total_sgst"]
            invoice.total_igst = taxes["total_igst"]
            invoice.total_tax = taxes["total_tax"]
            invoice.total_amount = taxes["grand_total"]
            invoice.amount_due = taxes["grand_total"] - float(invoice.amount_paid or 0)

            for idx, item_data in enumerate(taxes["items"]):
                item = InvoiceItem(
                    invoice_id=invoice.id,
                    company_id=company_id,
                    description=item_data.get("description", ""),
                    hsn_code=item_data.get("hsn_code"),
                    quantity=item_data["quantity"],
                    unit_price=item_data["unit_price"],
                    discount_percent=item_data.get("discount_percent", 0),
                    discount_amount=item_data["discount_amount"],
                    taxable_amount=item_data["taxable_amount"],
                    gst_rate=item_data.get("gst_rate", float(DEFAULT_GST_RATE)),
                    cgst=item_data["cgst"],
                    sgst=item_data["sgst"],
                    igst=item_data["igst"],
                    line_total=item_data["line_total"],
                    sort_order=idx,
                )
                db.add(item)

        await db.commit()
        await db.refresh(invoice)
        return invoice

    # ------------------------------------------------------------------
    # Get single
    # ------------------------------------------------------------------
    @staticmethod
    async def get_invoice(
        db: AsyncSession, company_id: int, invoice_id: int
    ) -> Invoice:
        """Fetch a single invoice with items and payments."""
        result = await db.execute(
            select(Invoice)
            .options(selectinload(Invoice.items), selectinload(Invoice.payments))
            .where(
                Invoice.id == invoice_id,
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
            )
        )
        invoice = result.scalars().first()
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")
        return invoice

    # ------------------------------------------------------------------
    # List with filters / pagination
    # ------------------------------------------------------------------
    @staticmethod
    async def list_invoices(
        db: AsyncSession,
        company_id: int,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Return a paginated, filterable list of invoices."""
        filters = filters or {}
        page = int(filters.get("page", 1))
        per_page = min(int(filters.get("per_page", 20)), 100)
        offset = (page - 1) * per_page

        base = select(Invoice).where(
            Invoice.company_id == company_id,
            Invoice.is_deleted == False,  # noqa: E712
        )

        if filters.get("status"):
            base = base.where(Invoice.status == filters["status"])
        if filters.get("client_id"):
            base = base.where(Invoice.client_id == int(filters["client_id"]))
        if filters.get("from_date"):
            base = base.where(Invoice.issue_date >= filters["from_date"])
        if filters.get("to_date"):
            base = base.where(Invoice.issue_date <= filters["to_date"])
        if filters.get("search"):
            search_term = f"%{filters['search']}%"
            base = base.where(Invoice.invoice_number.ilike(search_term))

        # Count
        count_q = select(func.count()).select_from(base.subquery())
        total = (await db.execute(count_q)).scalar() or 0

        # Fetch page
        query = base.order_by(Invoice.created_at.desc()).offset(offset).limit(per_page)
        result = await db.execute(query)
        invoices = result.scalars().all()

        return {
            "invoices": invoices,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        }

    # ------------------------------------------------------------------
    # Soft delete
    # ------------------------------------------------------------------
    @staticmethod
    async def delete_invoice(
        db: AsyncSession, company_id: int, invoice_id: int
    ) -> Dict[str, str]:
        """Soft-delete an invoice."""
        result = await db.execute(
            select(Invoice).where(
                Invoice.id == invoice_id, Invoice.company_id == company_id
            )
        )
        invoice = result.scalars().first()
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        if invoice.status == "paid":
            raise HTTPException(
                status_code=400, detail="Cannot delete a paid invoice."
            )

        invoice.is_deleted = True
        invoice.deleted_at = datetime.now(timezone.utc)
        await db.commit()
        return {"message": "Invoice deleted successfully."}

    # ------------------------------------------------------------------
    # Send via email
    # ------------------------------------------------------------------
    @staticmethod
    async def send_invoice(
        db: AsyncSession,
        company_id: int,
        invoice_id: int,
        email_data: Dict[str, Any],
    ) -> Dict[str, str]:
        """Mark invoice as sent and dispatch email (delegates to NotificationService)."""
        invoice = await InvoiceService.get_invoice(db, company_id, invoice_id)

        if invoice.status == "draft":
            invoice.status = "sent"
            invoice.sent_at = datetime.now(timezone.utc)
            await db.commit()

        # In production, generate PDF and send:
        # from app.services.pdf import PDFService
        # from app.services.notifications import NotificationService
        # pdf_url = await PDFService.generate_invoice_pdf(db, invoice.id)
        # await NotificationService.send_invoice_email(db, invoice)

        return {"message": f"Invoice {invoice.invoice_number} sent to {email_data.get('to', 'client')}."}

    # ------------------------------------------------------------------
    # Duplicate
    # ------------------------------------------------------------------
    @staticmethod
    async def duplicate_invoice(
        db: AsyncSession, company_id: int, invoice_id: int
    ) -> Invoice:
        """Create a copy of an existing invoice with a new number and draft status."""
        result = await db.execute(
            select(Invoice)
            .options(selectinload(Invoice.items))
            .where(Invoice.id == invoice_id, Invoice.company_id == company_id)
        )
        source = result.scalars().first()
        if source is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        new_number = await InvoiceService.get_next_number(db, company_id)

        new_invoice = Invoice(
            company_id=company_id,
            client_id=source.client_id,
            invoice_number=new_number,
            issue_date=date.today(),
            due_date=date.today() + timedelta(days=30),
            status="draft",
            subtotal=source.subtotal,
            total_cgst=source.total_cgst,
            total_sgst=source.total_sgst,
            total_igst=source.total_igst,
            total_tax=source.total_tax,
            total_amount=source.total_amount,
            amount_paid=0,
            amount_due=source.total_amount,
            notes=source.notes,
            terms=source.terms,
        )
        db.add(new_invoice)
        await db.flush()

        for src_item in source.items:
            item = InvoiceItem(
                invoice_id=new_invoice.id,
                company_id=company_id,
                description=src_item.description,
                hsn_code=src_item.hsn_code,
                quantity=src_item.quantity,
                unit_price=src_item.unit_price,
                discount_percent=src_item.discount_percent,
                discount_amount=src_item.discount_amount,
                taxable_amount=src_item.taxable_amount,
                gst_rate=src_item.gst_rate,
                cgst=src_item.cgst,
                sgst=src_item.sgst,
                igst=src_item.igst,
                line_total=src_item.line_total,
                sort_order=src_item.sort_order,
            )
            db.add(item)

        await db.commit()
        await db.refresh(new_invoice)
        return new_invoice

    # ------------------------------------------------------------------
    # Process recurring invoices
    # ------------------------------------------------------------------
    @staticmethod
    async def process_recurring(db: AsyncSession) -> List[int]:
        """Find all due recurring invoices and create new instances.

        Designed to be called by a scheduler (e.g. Celery beat / APScheduler).
        Returns a list of newly created invoice IDs.
        """
        today = date.today()
        result = await db.execute(
            select(Invoice)
            .options(selectinload(Invoice.items))
            .where(
                Invoice.is_recurring == True,  # noqa: E712
                Invoice.next_recurring_date <= today,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status != "cancelled",
            )
        )
        due_invoices = result.scalars().all()
        created_ids: List[int] = []

        for source in due_invoices:
            new_number = await InvoiceService.get_next_number(db, source.company_id)

            new_invoice = Invoice(
                company_id=source.company_id,
                client_id=source.client_id,
                invoice_number=new_number,
                issue_date=today,
                due_date=today + timedelta(days=30),
                status="sent",
                subtotal=source.subtotal,
                total_cgst=source.total_cgst,
                total_sgst=source.total_sgst,
                total_igst=source.total_igst,
                total_tax=source.total_tax,
                total_amount=source.total_amount,
                amount_paid=0,
                amount_due=source.total_amount,
                notes=source.notes,
                terms=source.terms,
            )
            db.add(new_invoice)
            await db.flush()

            for src_item in source.items:
                item = InvoiceItem(
                    invoice_id=new_invoice.id,
                    company_id=source.company_id,
                    description=src_item.description,
                    hsn_code=src_item.hsn_code,
                    quantity=src_item.quantity,
                    unit_price=src_item.unit_price,
                    discount_percent=src_item.discount_percent,
                    discount_amount=src_item.discount_amount,
                    taxable_amount=src_item.taxable_amount,
                    gst_rate=src_item.gst_rate,
                    cgst=src_item.cgst,
                    sgst=src_item.sgst,
                    igst=src_item.igst,
                    line_total=src_item.line_total,
                    sort_order=src_item.sort_order,
                )
                db.add(item)

            # Advance next recurring date
            interval = source.recurring_interval or "monthly"
            if interval == "weekly":
                source.next_recurring_date = today + timedelta(weeks=1)
            elif interval == "monthly":
                month = source.next_recurring_date.month % 12 + 1
                year = source.next_recurring_date.year + (1 if month == 1 else 0)
                day = min(source.next_recurring_date.day, 28)
                source.next_recurring_date = date(year, month, day)
            elif interval == "quarterly":
                month = source.next_recurring_date.month
                new_month = ((month - 1 + 3) % 12) + 1
                year = source.next_recurring_date.year + (1 if new_month <= month else 0)
                day = min(source.next_recurring_date.day, 28)
                source.next_recurring_date = date(year, new_month, day)
            elif interval == "yearly":
                source.next_recurring_date = date(
                    source.next_recurring_date.year + 1,
                    source.next_recurring_date.month,
                    min(source.next_recurring_date.day, 28),
                )

            created_ids.append(new_invoice.id)

        await db.commit()
        return created_ids
