"""AI service – natural-language invoice creation, chat, predictions, and insights.

Works with or without OpenAI. When OPENAI_API_KEY is not set, uses rule-based
local analysis for chat and invoice generation.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.payment import Payment

# ---------------------------------------------------------------------------
# OpenAI configuration (optional)
# ---------------------------------------------------------------------------
try:
    import openai
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False

OPENAI_MODEL = "gpt-4o"


def _has_openai() -> bool:
    return _OPENAI_AVAILABLE and bool(settings.OPENAI_API_KEY)


def _get_openai_client() -> "openai.AsyncOpenAI":
    if not _OPENAI_AVAILABLE:
        raise HTTPException(status_code=501, detail="OpenAI SDK not installed.")
    if not settings.OPENAI_API_KEY:
        raise HTTPException(status_code=501, detail="OPENAI_API_KEY not configured.")
    return openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


class AIService:
    """AI-powered business assistant for the billing platform."""

    # ------------------------------------------------------------------
    # Gather company context (shared helper)
    # ------------------------------------------------------------------
    @staticmethod
    async def _get_company_context(db: AsyncSession, company_id) -> Dict[str, Any]:
        today = date.today()
        month_start = today.replace(day=1)

        queries = {
            "total_invoices": select(func.count(Invoice.id)).where(
                Invoice.company_id == company_id, Invoice.is_deleted == False
            ),
            "outstanding_amount": select(func.coalesce(func.sum(Invoice.balance_due), 0)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status.in_(["sent", "partially_paid", "overdue"]),
            ),
            "overdue_count": select(func.count(Invoice.id)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status.in_(["sent", "partially_paid"]),
                Invoice.due_date < today,
            ),
            "month_revenue": select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.company_id == company_id,
                Payment.payment_date >= month_start,
            ),
            "total_clients": select(func.count(Client.id)).where(
                Client.company_id == company_id, Client.is_deleted == False
            ),
            "draft_invoices": select(func.count(Invoice.id)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status == "draft",
            ),
        }

        context: Dict[str, Any] = {"date": str(today)}
        for key, query in queries.items():
            result = await db.execute(query)
            val = result.scalar()
            context[key] = float(val) if isinstance(val, Decimal) else val

        # Top clients
        top_q = (
            select(Client.name, func.sum(Invoice.total_amount).label("revenue"))
            .join(Invoice, Invoice.client_id == Client.id)
            .where(Invoice.company_id == company_id, Invoice.is_deleted == False)
            .group_by(Client.name)
            .order_by(func.sum(Invoice.total_amount).desc())
            .limit(5)
        )
        top_result = await db.execute(top_q)
        context["top_clients"] = [
            {"name": r.name, "revenue": float(r.revenue)} for r in top_result.all()
        ]

        return context

    # ------------------------------------------------------------------
    # Generate invoice from natural language
    # ------------------------------------------------------------------
    @staticmethod
    async def generate_invoice_from_prompt(
        db: AsyncSession, company_id, prompt: str
    ) -> Dict[str, Any]:
        clients_result = await db.execute(
            select(Client.id, Client.name, Client.email).where(
                Client.company_id == company_id, Client.is_deleted == False
            )
        )
        clients = [{"id": str(c.id), "name": c.name, "email": c.email} for c in clients_result.all()]

        if _has_openai():
            system_prompt = (
                "You are a billing assistant. Extract invoice details from the user's "
                "message and return ONLY valid JSON. Schema:\n"
                '{"client_name":"string","items":[{"description":"string","quantity":number,'
                '"unit_price":number,"tax_rate":18}],"due_days":30,"notes":"string|null"}\n\n'
                f"Known clients: {json.dumps(clients, default=str)}"
            )
            client = _get_openai_client()
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1024,
            )
            raw = response.choices[0].message.content or "{}"
            raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
            raw = re.sub(r"\s*```$", "", raw.strip())
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise HTTPException(status_code=422, detail=f"AI returned invalid JSON: {exc}")
        else:
            # Local parsing fallback
            parsed = _parse_invoice_prompt_locally(prompt, clients)

        due_days = parsed.get("due_days", 30)
        today = date.today()
        return {
            "client_name": parsed.get("client_name"),
            "client_id": parsed.get("client_id"),
            "issue_date": today,
            "due_date": today + timedelta(days=due_days),
            "currency": "INR",
            "items": [
                {
                    "description": item.get("description", "Service"),
                    "quantity": Decimal(str(item.get("quantity", 1))),
                    "unit_price": Decimal(str(item.get("unit_price", 0))),
                    "tax_rate": Decimal(str(item.get("tax_rate", 18))),
                }
                for item in parsed.get("items", [])
            ],
            "notes": parsed.get("notes"),
            "confidence": 0.9 if _has_openai() else 0.6,
        }

    # ------------------------------------------------------------------
    # Chat
    # ------------------------------------------------------------------
    @staticmethod
    async def chat(
        db: AsyncSession,
        company_id,
        user_id,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        context = await AIService._get_company_context(db, company_id)

        if _has_openai():
            system_prompt = (
                "You are a helpful billing assistant. Answer using the company data below. "
                "Be concise. Format currency in INR (Indian Rupees).\n\n"
                f"Company data:\n{json.dumps(context, indent=2, default=str)}"
            )
            client = _get_openai_client()
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                temperature=0.3,
                max_tokens=1024,
            )
            reply = response.choices[0].message.content or "I couldn't generate a response."
        else:
            # Local rule-based chat
            reply = _local_chat_response(message, context)

        return {
            "reply": reply,
            "conversation_id": conversation_id or str(uuid.uuid4()),
            "suggested_actions": [],
        }

    # ------------------------------------------------------------------
    # Predict late payments
    # ------------------------------------------------------------------
    @staticmethod
    async def predict_late_payments(db: AsyncSession, company_id) -> list:
        open_inv_result = await db.execute(
            select(Invoice)
            .where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status.in_(["sent", "partially_paid"]),
            )
            .order_by(Invoice.due_date.asc())
        )
        open_invoices = open_inv_result.scalars().all()
        if not open_invoices:
            return []

        # Get client names
        client_ids = list({inv.client_id for inv in open_invoices if inv.client_id})
        client_names = {}
        if client_ids:
            cn_result = await db.execute(
                select(Client.id, Client.name).where(Client.id.in_(client_ids))
            )
            client_names = {r.id: r.name for r in cn_result.all()}

        today = date.today()
        predictions = []

        for inv in open_invoices:
            days_until_due = (inv.due_date - today).days if inv.due_date else 0
            risk_score = 0.0

            if days_until_due < 0:
                risk_score += min(0.5, abs(days_until_due) * 0.015)
            if inv.status == "partially_paid" and days_until_due < 7:
                risk_score += 0.2
            if float(inv.total_amount or 0) > 100000:
                risk_score += 0.1
            if days_until_due < 3 and days_until_due >= 0:
                risk_score += 0.1

            risk_score = min(risk_score, 1.0)

            predictions.append(type('Prediction', (), {
                'invoice_id': inv.id,
                'invoice_number': inv.invoice_number,
                'client_name': client_names.get(inv.client_id, "Unknown"),
                'amount_due': inv.balance_due or Decimal("0"),
                'due_date': inv.due_date,
                'predicted_payment_date': inv.due_date + timedelta(days=max(int(risk_score * 30), 0)) if inv.due_date else None,
                'risk_score': round(risk_score, 2),
                'risk_level': "high" if risk_score >= 0.5 else "medium" if risk_score >= 0.25 else "low",
            })())

        predictions.sort(key=lambda p: p.risk_score, reverse=True)
        return predictions

    # ------------------------------------------------------------------
    # Revenue forecasting
    # ------------------------------------------------------------------
    @staticmethod
    async def forecast_revenue(db: AsyncSession, company_id, months_ahead: int = 6) -> Dict[str, Any]:
        today = date.today()
        six_months_ago = today.replace(day=1)
        for _ in range(6):
            six_months_ago = (six_months_ago - timedelta(days=1)).replace(day=1)

        monthly_q = (
            select(
                func.date_trunc("month", Payment.payment_date).label("month"),
                func.sum(Payment.amount).label("revenue"),
            )
            .where(
                Payment.company_id == company_id,
                Payment.payment_date >= six_months_ago,
            )
            .group_by(func.date_trunc("month", Payment.payment_date))
            .order_by(func.date_trunc("month", Payment.payment_date))
        )
        result = await db.execute(monthly_q)
        history = [{"month": str(r.month), "revenue": float(r.revenue)} for r in result.all()]

        if len(history) < 2:
            # Return empty forecast with zero values
            forecast = []
            current_month = today.replace(day=1)
            for i in range(1, months_ahead + 1):
                next_m = current_month.month + i
                year = current_month.year + (next_m - 1) // 12
                month = ((next_m - 1) % 12) + 1
                forecast.append(type('FP', (), {
                    'period': f"{year}-{month:02d}",
                    'predicted_revenue': Decimal("0"),
                    'lower_bound': Decimal("0"),
                    'upper_bound': Decimal("0"),
                })())
            return type('Forecast', (), {
                'forecast': forecast,
                'total_predicted': Decimal("0"),
                'model_accuracy': 0.0,
            })()

        revenues = [h["revenue"] for h in history]
        weights = list(range(1, len(revenues) + 1))
        total_weight = sum(weights)
        wma = sum(r * w for r, w in zip(revenues, weights)) / total_weight
        recent = revenues[-3:] if len(revenues) >= 3 else revenues
        trend = (recent[-1] - recent[0]) / len(recent) if len(recent) >= 2 else 0

        forecast = []
        current_month = today.replace(day=1)
        total = Decimal("0")
        for i in range(1, months_ahead + 1):
            next_m = current_month.month + i
            year = current_month.year + (next_m - 1) // 12
            month = ((next_m - 1) % 12) + 1
            projected = max(wma + trend * i, 0)
            total += Decimal(str(round(projected, 2)))
            forecast.append(type('FP', (), {
                'period': f"{year}-{month:02d}",
                'predicted_revenue': Decimal(str(round(projected, 2))),
                'lower_bound': Decimal(str(round(projected * 0.8, 2))),
                'upper_bound': Decimal(str(round(projected * 1.2, 2))),
            })())

        return type('Forecast', (), {
            'forecast': forecast,
            'total_predicted': total,
            'model_accuracy': min(0.5 + len(history) * 0.08, 0.95),
        })()

    # ------------------------------------------------------------------
    # Business insights
    # ------------------------------------------------------------------
    @staticmethod
    async def generate_insights(db: AsyncSession, company_id) -> list:
        today = date.today()
        insights = []

        # Overdue invoices
        overdue_result = await db.execute(
            select(
                func.count(Invoice.id).label("count"),
                func.coalesce(func.sum(Invoice.balance_due), 0).label("total"),
            ).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status.in_(["sent", "partially_paid"]),
                Invoice.due_date < today,
            )
        )
        overdue = overdue_result.first()
        if overdue and overdue.count > 0:
            insights.append(type('Insight', (), {
                'category': "collections",
                'title': f"{overdue.count} overdue invoice(s) need attention",
                'description': f"Total overdue amount: INR {float(overdue.total):,.2f}. Send payment reminders to improve cash flow.",
                'severity': "warning",
                'suggested_action': "Send payment reminders",
            })())

        # Draft invoices
        draft_result = await db.execute(
            select(func.count(Invoice.id)).where(
                Invoice.company_id == company_id,
                Invoice.is_deleted == False,
                Invoice.status == "draft",
            )
        )
        draft_count = draft_result.scalar() or 0
        if draft_count > 0:
            insights.append(type('Insight', (), {
                'category': "operations",
                'title': f"{draft_count} draft invoice(s) pending",
                'description': "Review and send draft invoices to start the payment cycle.",
                'severity': "info",
                'suggested_action': "Review drafts",
            })())

        # Total clients
        client_count_result = await db.execute(
            select(func.count(Client.id)).where(
                Client.company_id == company_id, Client.is_deleted == False
            )
        )
        client_count = client_count_result.scalar() or 0
        if client_count == 0:
            insights.append(type('Insight', (), {
                'category': "growth",
                'title': "Add your first client",
                'description': "Start by adding clients to create and send invoices.",
                'severity': "info",
                'suggested_action': "Add a client",
            })())

        # If no insights, add a positive one
        if not insights:
            insights.append(type('Insight', (), {
                'category': "general",
                'title': "Everything looks good!",
                'description': "No urgent issues found. Keep up the great work managing your business.",
                'severity': "info",
                'suggested_action': None,
            })())

        return insights


# ---------------------------------------------------------------------------
# Local fallback helpers (no OpenAI needed)
# ---------------------------------------------------------------------------

def _parse_invoice_prompt_locally(prompt: str, clients: list) -> dict:
    """Simple regex-based invoice parsing."""
    result: Dict[str, Any] = {"items": [], "due_days": 30}

    # Try to find client name
    for c in clients:
        if c["name"].lower() in prompt.lower():
            result["client_name"] = c["name"]
            result["client_id"] = c["id"]
            break

    # Try to extract amount (e.g. ₹50,000 or 50000 or Rs 50000)
    amount_match = re.search(r'[₹Rs.\s]*([\d,]+(?:\.\d{2})?)', prompt)
    amount = 0
    if amount_match:
        amount = float(amount_match.group(1).replace(",", ""))

    # Try to extract description
    desc_patterns = [
        r'for\s+(.+?)(?:\s+(?:at|for|₹|Rs|worth|amount))',
        r'for\s+(.+?)(?:\s*$)',
    ]
    description = "Professional services"
    for pattern in desc_patterns:
        m = re.search(pattern, prompt, re.IGNORECASE)
        if m:
            description = m.group(1).strip().rstrip(",.")
            break

    if amount > 0:
        result["items"] = [{
            "description": description,
            "quantity": 1,
            "unit_price": amount,
            "tax_rate": 18,
        }]
    else:
        result["items"] = [{
            "description": description,
            "quantity": 1,
            "unit_price": 0,
            "tax_rate": 18,
        }]

    return result


def _local_chat_response(message: str, context: Dict[str, Any]) -> str:
    """Generate a response using company context without OpenAI."""
    msg = message.lower()

    if any(w in msg for w in ["unpaid", "overdue", "outstanding", "due", "pending"]):
        outstanding = context.get("outstanding_amount", 0)
        overdue = context.get("overdue_count", 0)
        return (
            f"Here's your outstanding summary:\n\n"
            f"- **Outstanding amount:** INR {outstanding:,.2f}\n"
            f"- **Overdue invoices:** {overdue}\n"
            f"- **Total open invoices:** {context.get('total_invoices', 0)}\n\n"
            f"Would you like me to help with sending payment reminders?"
        )

    if any(w in msg for w in ["revenue", "income", "earning", "collection"]):
        month_rev = context.get("month_revenue", 0)
        return (
            f"Here's your revenue summary:\n\n"
            f"- **This month's collections:** INR {month_rev:,.2f}\n"
            f"- **Total clients:** {context.get('total_clients', 0)}\n"
            f"- **Total invoices:** {context.get('total_invoices', 0)}\n\n"
            f"Top clients by revenue:\n"
            + "\n".join(
                f"  - {c['name']}: INR {c['revenue']:,.2f}"
                for c in context.get("top_clients", [])
            )
            if context.get("top_clients") else "No revenue data yet."
        )

    if any(w in msg for w in ["client", "customer"]):
        total = context.get("total_clients", 0)
        top = context.get("top_clients", [])
        lines = [f"You have **{total} client(s)**."]
        if top:
            lines.append("\nTop clients by revenue:")
            for c in top:
                lines.append(f"  - {c['name']}: INR {c['revenue']:,.2f}")
        return "\n".join(lines)

    if any(w in msg for w in ["invoice", "bill"]):
        total = context.get("total_invoices", 0)
        draft = context.get("draft_invoices", 0)
        return (
            f"Invoice summary:\n\n"
            f"- **Total invoices:** {total}\n"
            f"- **Draft invoices:** {draft}\n"
            f"- **Outstanding amount:** INR {context.get('outstanding_amount', 0):,.2f}\n\n"
            f"You can create a new invoice from the Invoices page, or tell me something like "
            f"'Create an invoice for [client] for [amount]'."
        )

    if any(w in msg for w in ["forecast", "predict", "future", "next month"]):
        return (
            f"Based on your current data:\n\n"
            f"- **This month's collections:** INR {context.get('month_revenue', 0):,.2f}\n"
            f"- **Outstanding amount:** INR {context.get('outstanding_amount', 0):,.2f}\n\n"
            f"For detailed forecasting, check the Revenue Forecast section or add more historical data."
        )

    if any(w in msg for w in ["help", "what can you do", "hi", "hello"]):
        return (
            "I can help you with:\n\n"
            "- **Invoice status** — 'Show me unpaid invoices'\n"
            "- **Revenue analysis** — 'What's my revenue this month?'\n"
            "- **Client insights** — 'Who are my top clients?'\n"
            "- **Create invoices** — 'Create invoice for ABC Corp for ₹50,000'\n"
            "- **Forecasting** — 'What's my revenue forecast?'\n\n"
            "Just ask me anything about your business!"
        )

    # Default response
    return (
        f"Here's a quick snapshot of your business:\n\n"
        f"- **Total invoices:** {context.get('total_invoices', 0)}\n"
        f"- **Total clients:** {context.get('total_clients', 0)}\n"
        f"- **Outstanding:** INR {context.get('outstanding_amount', 0):,.2f}\n"
        f"- **This month's revenue:** INR {context.get('month_revenue', 0):,.2f}\n\n"
        f"Try asking about specific topics like invoices, revenue, clients, or forecasts!"
    )
