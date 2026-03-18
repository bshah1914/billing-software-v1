"""Client service – CRUD, search, and revenue analytics per client."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.client import Client
from app.models.invoice import Invoice
from app.models.payment import Payment


class ClientService:
    """Manages client records with multi-tenant isolation."""

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------
    @staticmethod
    async def create_client(
        db: AsyncSession, company_id: int, data: Dict[str, Any]
    ) -> Client:
        """Create a new client for the company.

        ``data`` keys: name, email, phone, gstin, billing_address, state,
        city, pincode, contact_person, notes.
        """
        # Check duplicate email within company
        if data.get("email"):
            existing = await db.execute(
                select(Client).where(
                    Client.company_id == company_id,
                    Client.email == data["email"],
                    Client.is_deleted == False,  # noqa: E712
                )
            )
            if existing.scalars().first():
                raise HTTPException(
                    status_code=409,
                    detail="A client with this email already exists.",
                )

        client = Client(
            company_id=company_id,
            name=data["name"],
            email=data.get("email"),
            phone=data.get("phone"),
            gstin=data.get("gstin"),
            billing_address=data.get("billing_address"),
            state=data.get("state"),
            city=data.get("city"),
            pincode=data.get("pincode"),
            contact_person=data.get("contact_person"),
            notes=data.get("notes"),
        )
        db.add(client)
        await db.commit()
        await db.refresh(client)
        return client

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    @staticmethod
    async def update_client(
        db: AsyncSession, company_id: int, client_id: int, data: Dict[str, Any]
    ) -> Client:
        result = await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.company_id == company_id,
                Client.is_deleted == False,  # noqa: E712
            )
        )
        client = result.scalars().first()
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found.")

        updatable = (
            "name", "email", "phone", "gstin", "billing_address",
            "state", "city", "pincode", "contact_person", "notes",
        )
        for field in updatable:
            if field in data:
                setattr(client, field, data[field])

        await db.commit()
        await db.refresh(client)
        return client

    # ------------------------------------------------------------------
    # Get with revenue stats
    # ------------------------------------------------------------------
    @staticmethod
    async def get_client(
        db: AsyncSession, company_id: int, client_id: int
    ) -> Dict[str, Any]:
        """Return client record enriched with revenue statistics."""
        result = await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.company_id == company_id,
                Client.is_deleted == False,  # noqa: E712
            )
        )
        client = result.scalars().first()
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found.")

        # Revenue stats
        stats_result = await db.execute(
            select(
                func.count(Invoice.id).label("total_invoices"),
                func.coalesce(func.sum(Invoice.total_amount), 0).label("total_billed"),
                func.coalesce(func.sum(Invoice.amount_paid), 0).label("total_paid"),
                func.coalesce(func.sum(Invoice.amount_due), 0).label("total_outstanding"),
            ).where(
                Invoice.client_id == client_id,
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
            )
        )
        stats = stats_result.first()

        return {
            "client": client,
            "stats": {
                "total_invoices": stats.total_invoices if stats else 0,
                "total_billed": float(stats.total_billed) if stats else 0,
                "total_paid": float(stats.total_paid) if stats else 0,
                "total_outstanding": float(stats.total_outstanding) if stats else 0,
            },
        }

    # ------------------------------------------------------------------
    # List with search / filter / pagination
    # ------------------------------------------------------------------
    @staticmethod
    async def list_clients(
        db: AsyncSession,
        company_id: int,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        filters = filters or {}
        page = int(filters.get("page", 1))
        per_page = min(int(filters.get("per_page", 20)), 100)
        offset = (page - 1) * per_page

        base = select(Client).where(
            Client.company_id == company_id,
            Client.is_deleted == False,  # noqa: E712
        )

        if filters.get("search"):
            term = f"%{filters['search']}%"
            base = base.where(
                or_(
                    Client.name.ilike(term),
                    Client.email.ilike(term),
                    Client.phone.ilike(term),
                    Client.gstin.ilike(term),
                )
            )
        if filters.get("state"):
            base = base.where(Client.state == filters["state"])

        count_q = select(func.count()).select_from(base.subquery())
        total = (await db.execute(count_q)).scalar() or 0

        sort_field = getattr(Client, filters.get("sort_by", "created_at"), Client.created_at)
        sort_dir = sort_field.asc() if filters.get("sort_order") == "asc" else sort_field.desc()

        query = base.order_by(sort_dir).offset(offset).limit(per_page)
        result = await db.execute(query)
        clients = result.scalars().all()

        return {
            "clients": clients,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        }

    # ------------------------------------------------------------------
    # Soft delete
    # ------------------------------------------------------------------
    @staticmethod
    async def delete_client(
        db: AsyncSession, company_id: int, client_id: int
    ) -> Dict[str, str]:
        result = await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.company_id == company_id,
                Client.is_deleted == False,  # noqa: E712
            )
        )
        client = result.scalars().first()
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found.")

        # Check for unpaid invoices
        unpaid = await db.execute(
            select(func.count(Invoice.id)).where(
                Invoice.client_id == client_id,
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            )
        )
        if (unpaid.scalar() or 0) > 0:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete client with outstanding invoices.",
            )

        client.is_deleted = True
        client.deleted_at = datetime.now(timezone.utc)
        await db.commit()
        return {"message": "Client deleted successfully."}

    # ------------------------------------------------------------------
    # Client invoices
    # ------------------------------------------------------------------
    @staticmethod
    async def get_client_invoices(
        db: AsyncSession, company_id: int, client_id: int
    ) -> List[Invoice]:
        result = await db.execute(
            select(Invoice).where(
                Invoice.client_id == client_id,
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,  # noqa: E712
            ).order_by(Invoice.created_at.desc())
        )
        return result.scalars().all()

    # ------------------------------------------------------------------
    # Client payments
    # ------------------------------------------------------------------
    @staticmethod
    async def get_client_payments(
        db: AsyncSession, company_id: int, client_id: int
    ) -> List[Payment]:
        result = await db.execute(
            select(Payment)
            .join(Invoice, Payment.invoice_id == Invoice.id)
            .where(
                Invoice.client_id == client_id,
                Invoice.company_id == company_id,
            )
            .order_by(Payment.created_at.desc())
        )
        return result.scalars().all()
