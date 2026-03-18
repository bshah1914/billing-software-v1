"""Notification service – in-app notifications, email dispatch, and reminders."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.client import Client
from app.models.company import Company
from app.models.invoice import Invoice
from app.models.notification import Notification

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Email configuration
# ---------------------------------------------------------------------------
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "Billing Platform")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "noreply@example.com")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")


class NotificationService:
    """Manages in-app notifications and outbound emails."""

    # ------------------------------------------------------------------
    # Create in-app notification
    # ------------------------------------------------------------------
    @staticmethod
    async def create_notification(
        db: AsyncSession,
        company_id: int,
        user_id: int,
        type: str,
        title: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Notification:
        """Persist an in-app notification for a user.

        ``type`` examples: 'invoice_sent', 'payment_received', 'invoice_overdue',
        'system', 'reminder'.
        """
        notification = Notification(
            company_id=company_id,
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            metadata=metadata or {},
            is_read=False,
        )
        db.add(notification)
        await db.commit()
        await db.refresh(notification)
        return notification

    # ------------------------------------------------------------------
    # Send generic email
    # ------------------------------------------------------------------
    @staticmethod
    async def send_email(
        to: str,
        subject: str,
        html_body: str,
    ) -> bool:
        """Send an HTML email via SMTP.

        Returns True on success, False on failure (logs the error).
        """
        try:
            import emails  # type: ignore[import-untyped]

            msg = emails.html(
                subject=subject,
                html=html_body,
                mail_from=(SMTP_FROM_NAME, SMTP_FROM_EMAIL),
            )
            smtp_options: Dict[str, Any] = {
                "host": SMTP_HOST,
                "port": SMTP_PORT,
                "tls": True,
            }
            if SMTP_USER:
                smtp_options["user"] = SMTP_USER
                smtp_options["password"] = SMTP_PASSWORD

            response = msg.send(to=to, smtp=smtp_options)

            if response.status_code not in (250, 251):
                logger.error(
                    "Email send failed to=%s status=%s", to, response.status_code
                )
                return False

            logger.info("Email sent successfully to=%s subject=%s", to, subject)
            return True

        except Exception:
            logger.exception("Failed to send email to=%s", to)
            return False

    # ------------------------------------------------------------------
    # Send invoice email
    # ------------------------------------------------------------------
    @staticmethod
    async def send_invoice_email(
        db: AsyncSession, invoice: Invoice
    ) -> bool:
        """Send the invoice to the client with a PDF attachment link."""
        if not invoice.client_id:
            logger.warning("Invoice %s has no client; skipping email.", invoice.id)
            return False

        # Fetch client
        client_result = await db.execute(
            select(Client).where(Client.id == invoice.client_id)
        )
        client = client_result.scalars().first()
        if not client or not client.email:
            logger.warning("Client %s has no email; skipping.", invoice.client_id)
            return False

        # Fetch company
        company_result = await db.execute(
            select(Company).where(Company.id == invoice.company_id)
        )
        company = company_result.scalars().first()
        company_name = company.name if company else "Our Company"

        pdf_link = getattr(invoice, "pdf_url", None) or f"{BASE_URL}/invoices/{invoice.id}/pdf"

        html_body = f"""\
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #2563eb;">Invoice from {company_name}</h2>
            <p>Dear {client.name},</p>
            <p>Please find your invoice details below:</p>
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                <tr style="background: #f3f4f6;">
                    <td style="padding: 10px; font-weight: bold;">Invoice Number</td>
                    <td style="padding: 10px;">{invoice.invoice_number}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Issue Date</td>
                    <td style="padding: 10px;">{invoice.issue_date}</td>
                </tr>
                <tr style="background: #f3f4f6;">
                    <td style="padding: 10px; font-weight: bold;">Due Date</td>
                    <td style="padding: 10px;">{invoice.due_date}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Amount Due</td>
                    <td style="padding: 10px; font-size: 18px; color: #2563eb;">
                        &#8377; {float(invoice.amount_due or invoice.total_amount):,.2f}
                    </td>
                </tr>
            </table>
            <p>
                <a href="{pdf_link}"
                   style="display: inline-block; background: #2563eb; color: white;
                          padding: 12px 24px; text-decoration: none; border-radius: 6px;">
                    View / Download Invoice
                </a>
            </p>
            <p style="color: #666; font-size: 12px; margin-top: 30px;">
                If you have any questions, please don't hesitate to contact us.
            </p>
        </div>
        """

        return await NotificationService.send_email(
            to=client.email,
            subject=f"Invoice {invoice.invoice_number} from {company_name}",
            html_body=html_body,
        )

    # ------------------------------------------------------------------
    # Send payment reminder
    # ------------------------------------------------------------------
    @staticmethod
    async def send_payment_reminder(
        db: AsyncSession, invoice: Invoice
    ) -> bool:
        """Send a payment reminder for an overdue or upcoming-due invoice."""
        if not invoice.client_id:
            return False

        client_result = await db.execute(
            select(Client).where(Client.id == invoice.client_id)
        )
        client = client_result.scalars().first()
        if not client or not client.email:
            return False

        company_result = await db.execute(
            select(Company).where(Company.id == invoice.company_id)
        )
        company = company_result.scalars().first()
        company_name = company.name if company else "Our Company"

        days_overdue = (datetime.now(timezone.utc).date() - invoice.due_date).days if invoice.due_date else 0
        urgency = "overdue" if days_overdue > 0 else "upcoming"

        if urgency == "overdue":
            subject = f"Payment Reminder: Invoice {invoice.invoice_number} is {days_overdue} days overdue"
            heading = f"Your payment is {days_overdue} days overdue"
            color = "#dc2626"
        else:
            subject = f"Payment Reminder: Invoice {invoice.invoice_number} due soon"
            heading = "Friendly payment reminder"
            color = "#f59e0b"

        html_body = f"""\
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: {color};">{heading}</h2>
            <p>Dear {client.name},</p>
            <p>This is a reminder regarding the following invoice:</p>
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                <tr style="background: #f3f4f6;">
                    <td style="padding: 10px; font-weight: bold;">Invoice</td>
                    <td style="padding: 10px;">{invoice.invoice_number}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Due Date</td>
                    <td style="padding: 10px;">{invoice.due_date}</td>
                </tr>
                <tr style="background: #f3f4f6;">
                    <td style="padding: 10px; font-weight: bold;">Balance Due</td>
                    <td style="padding: 10px; font-size: 18px; color: {color};">
                        &#8377; {float(invoice.amount_due or 0):,.2f}
                    </td>
                </tr>
            </table>
            <p>Please arrange payment at your earliest convenience.</p>
            <p style="color: #666; font-size: 12px; margin-top: 30px;">
                If you've already made this payment, please disregard this reminder.
                — {company_name}
            </p>
        </div>
        """

        return await NotificationService.send_email(
            to=client.email,
            subject=subject,
            html_body=html_body,
        )

    # ------------------------------------------------------------------
    # Get user notifications
    # ------------------------------------------------------------------
    @staticmethod
    async def get_user_notifications(
        db: AsyncSession,
        user_id: int,
        unread_only: bool = False,
    ) -> List[Notification]:
        """Fetch notifications for a user, optionally filtered to unread."""
        query = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            query = query.where(Notification.is_read == False)  # noqa: E712
        query = query.order_by(Notification.created_at.desc()).limit(100)

        result = await db.execute(query)
        return result.scalars().all()

    # ------------------------------------------------------------------
    # Mark single as read
    # ------------------------------------------------------------------
    @staticmethod
    async def mark_read(
        db: AsyncSession, notification_id: int
    ) -> Dict[str, str]:
        """Mark a single notification as read."""
        result = await db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        notification = result.scalars().first()
        if notification is None:
            raise HTTPException(status_code=404, detail="Notification not found.")

        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        await db.commit()
        return {"message": "Notification marked as read."}

    # ------------------------------------------------------------------
    # Mark all as read
    # ------------------------------------------------------------------
    @staticmethod
    async def mark_all_read(
        db: AsyncSession, user_id: int
    ) -> Dict[str, str]:
        """Mark all of a user's notifications as read."""
        await db.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read == False,  # noqa: E712
            )
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await db.commit()
        return {"message": "All notifications marked as read."}

    # ------------------------------------------------------------------
    # Telegram notifications
    # ------------------------------------------------------------------
    @staticmethod
    async def send_telegram(
        chat_id: str,
        message: str,
    ) -> bool:
        """Send a Telegram message via Bot API.

        Requires TELEGRAM_BOT_TOKEN and chat_id.
        """
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not bot_token or not chat_id:
            logger.warning("Telegram not configured (missing bot token or chat_id)")
            return False

        try:
            import httpx
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json={
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                })
                if resp.status_code == 200:
                    logger.info(f"Telegram message sent to {chat_id}")
                    return True
                else:
                    logger.error(f"Telegram API error: {resp.status_code} - {resp.text}")
                    return False
        except Exception as exc:
            logger.error(f"Telegram send failed: {exc}")
            return False

    @staticmethod
    async def send_invoice_telegram(
        db: AsyncSession,
        invoice_id,
        chat_id: str,
    ) -> bool:
        """Send an invoice notification via Telegram."""
        result = await db.execute(
            select(Invoice).where(Invoice.id == invoice_id)
        )
        invoice = result.scalars().first()
        if not invoice:
            return False

        client_result = await db.execute(
            select(Client).where(Client.id == invoice.client_id)
        )
        client = client_result.scalars().first()

        message = (
            f"📄 <b>Invoice {invoice.invoice_number}</b>\n\n"
            f"Client: {client.name if client else 'N/A'}\n"
            f"Amount: ₹{invoice.total_amount:,.2f}\n"
            f"Due: {invoice.due_date}\n"
            f"Status: {invoice.status}\n\n"
            f"Balance Due: ₹{invoice.balance_due:,.2f}"
        )
        return await NotificationService.send_telegram(chat_id, message)

    @staticmethod
    async def send_payment_telegram(
        amount,
        invoice_number: str,
        client_name: str,
        chat_id: str,
    ) -> bool:
        """Send a payment received notification via Telegram."""
        message = (
            f"💰 <b>Payment Received</b>\n\n"
            f"Amount: ₹{float(amount):,.2f}\n"
            f"Invoice: {invoice_number}\n"
            f"Client: {client_name}"
        )
        return await NotificationService.send_telegram(chat_id, message)

    # ------------------------------------------------------------------
    # WhatsApp sharing
    # ------------------------------------------------------------------
    @staticmethod
    def send_whatsapp_invoice(
        phone: str,
        invoice_number: str,
        total_amount: float,
        client_name: str,
        portal_link: str,
    ) -> str:
        """Generate a WhatsApp share URL (wa.me) with a pre-filled invoice message.

        Returns the full URL string that the frontend can open in a new tab / redirect.
        """
        import urllib.parse

        message = (
            f"Hi {client_name},\n\n"
            f"Your invoice *{invoice_number}* for ₹{total_amount:,.2f} is ready.\n\n"
            f"View / download your invoice here:\n{portal_link}\n\n"
            f"Please let us know if you have any questions.\n"
            f"Thank you!"
        )

        # Normalize phone: strip spaces/dashes, ensure no leading +
        clean_phone = phone.strip().replace(" ", "").replace("-", "")
        if clean_phone.startswith("+"):
            clean_phone = clean_phone[1:]

        encoded_message = urllib.parse.quote(message)
        return f"https://wa.me/{clean_phone}?text={encoded_message}"
