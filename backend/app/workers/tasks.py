import logging
import smtplib
from datetime import date, datetime, timedelta, timezone
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from uuid import UUID

from celery import shared_task
from jinja2 import Environment, FileSystemLoader
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def get_db_session() -> Session:
    """Create a new database session for use in Celery tasks."""
    return SessionLocal()


def _send_email(to_email: str, subject: str, html_body: str, attachments: list | None = None) -> bool:
    """Send an email via SMTP. Returns True on success, False on failure."""
    try:
        msg = MIMEMultipart("mixed")
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg["Subject"] = subject

        html_part = MIMEText(html_body, "html")
        msg.attach(html_part)

        if attachments:
            for filename, content, mime_type in attachments:
                attachment = MIMEApplication(content, Name=filename)
                attachment["Content-Disposition"] = f'attachment; filename="{filename}"'
                msg.attach(attachment)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent successfully to {to_email}: {subject}")
        return True

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


@shared_task(
    bind=True,
    name="app.workers.tasks.send_invoice_email_task",
    max_retries=3,
    default_retry_delay=120,
    acks_late=True,
)
def send_invoice_email_task(self, invoice_id: str) -> dict:
    """Send invoice email to the client with PDF attachment."""
    db = get_db_session()
    try:
        from app.models.invoice import Invoice
        from app.models.client import Client
        from app.models.company import Company

        invoice = db.query(Invoice).filter(Invoice.id == UUID(invoice_id)).first()
        if not invoice:
            logger.error(f"Invoice {invoice_id} not found")
            return {"status": "error", "message": "Invoice not found"}

        client = db.query(Client).filter(Client.id == invoice.client_id).first()
        company = db.query(Company).filter(Company.id == invoice.company_id).first()

        if not client or not client.email:
            logger.warning(f"Client for invoice {invoice_id} has no email address")
            return {"status": "skipped", "message": "Client has no email address"}

        # Build email body
        env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
        try:
            template = env.get_template("invoice_email.html")
        except Exception:
            # Fallback to a simple email body
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2>Invoice {invoice.invoice_number}</h2>
                <p>Dear {client.contact_person or client.name},</p>
                <p>Please find attached invoice <strong>{invoice.invoice_number}</strong>
                from <strong>{company.name}</strong>.</p>
                <table style="border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Invoice Number</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.invoice_number}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Issue Date</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.issue_date}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Due Date</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.due_date}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Total Amount</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.currency} {invoice.total_amount}</td></tr>
                </table>
                <p>Please make the payment by the due date.</p>
                <p>Thank you for your business!</p>
                <p style="color: #999; font-size: 12px;">This is an automated email from {company.name}.</p>
            </body>
            </html>
            """
        else:
            html_body = template.render(
                invoice=invoice,
                client=client,
                company=company,
            )

        # Attach PDF if available
        attachments = []
        if invoice.pdf_url:
            try:
                import boto3

                s3 = boto3.client(
                    "s3",
                    region_name=settings.S3_REGION,
                    aws_access_key_id=settings.S3_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
                    endpoint_url=settings.S3_ENDPOINT_URL or None,
                )
                key = invoice.pdf_url.split("/", 3)[-1] if "://" in invoice.pdf_url else invoice.pdf_url
                response = s3.get_object(Bucket=settings.S3_BUCKET_NAME, Key=key)
                pdf_content = response["Body"].read()
                attachments.append((
                    f"{invoice.invoice_number}.pdf",
                    pdf_content,
                    "application/pdf",
                ))
            except Exception as e:
                logger.warning(f"Could not attach PDF for invoice {invoice_id}: {e}")

        subject = f"Invoice {invoice.invoice_number} from {company.name}"
        success = _send_email(client.email, subject, html_body, attachments)

        if success:
            invoice.sent_at = datetime.now(timezone.utc)
            if invoice.status == "draft":
                invoice.status = "sent"
            db.commit()
            return {"status": "success", "message": f"Invoice email sent to {client.email}"}
        else:
            raise Exception("Email delivery failed")

    except Exception as exc:
        db.rollback()
        logger.error(f"Error sending invoice email for {invoice_id}: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@shared_task(
    bind=True,
    name="app.workers.tasks.send_payment_reminder_task",
    max_retries=3,
    default_retry_delay=120,
    acks_late=True,
)
def send_payment_reminder_task(self, invoice_id: str | None = None) -> dict:
    """Send payment reminder for a specific invoice or all overdue/due-soon invoices."""
    db = get_db_session()
    try:
        from app.models.invoice import Invoice
        from app.models.client import Client
        from app.models.company import Company

        if invoice_id:
            invoices = db.query(Invoice).filter(
                Invoice.id == UUID(invoice_id),
                Invoice.status.in_(["sent", "viewed", "partially_paid", "overdue"]),
                Invoice.is_active == True,
            ).all()
        else:
            # Find invoices due within 3 days or already overdue
            reminder_date = date.today() + timedelta(days=3)
            invoices = db.query(Invoice).filter(
                Invoice.status.in_(["sent", "viewed", "partially_paid", "overdue"]),
                Invoice.due_date <= reminder_date,
                Invoice.is_active == True,
            ).all()

        sent_count = 0
        errors = []

        for invoice in invoices:
            client = db.query(Client).filter(Client.id == invoice.client_id).first()
            company = db.query(Company).filter(Company.id == invoice.company_id).first()

            if not client or not client.email:
                continue

            is_overdue = invoice.due_date < date.today()
            subject_prefix = "OVERDUE" if is_overdue else "Payment Reminder"

            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2>{subject_prefix}: Invoice {invoice.invoice_number}</h2>
                <p>Dear {client.contact_person or client.name},</p>
                <p>This is a {"reminder that your payment is overdue" if is_overdue else "friendly reminder about your upcoming payment"}
                for invoice <strong>{invoice.invoice_number}</strong>.</p>
                <table style="border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Invoice Number</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.invoice_number}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Due Date</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.due_date}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Amount Due</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{invoice.currency} {invoice.amount_due}</td></tr>
                </table>
                <p>Please make the payment at your earliest convenience.</p>
                <p>If you have already made the payment, please disregard this email.</p>
                <p>Thank you,<br>{company.name}</p>
            </body>
            </html>
            """

            subject = f"{subject_prefix}: Invoice {invoice.invoice_number} - {invoice.currency} {invoice.amount_due}"
            success = _send_email(client.email, subject, html_body)

            if success:
                sent_count += 1
            else:
                errors.append(f"Failed to send reminder for invoice {invoice.invoice_number}")

        logger.info(f"Payment reminders sent: {sent_count}, errors: {len(errors)}")
        return {
            "status": "success",
            "sent_count": sent_count,
            "error_count": len(errors),
            "errors": errors,
        }

    except Exception as exc:
        db.rollback()
        logger.error(f"Error sending payment reminders: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@shared_task(
    bind=True,
    name="app.workers.tasks.generate_pdf_task",
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
)
def generate_pdf_task(self, invoice_id: str) -> dict:
    """Generate a PDF for the given invoice using WeasyPrint."""
    db = get_db_session()
    try:
        from app.models.invoice import Invoice
        from app.models.invoice_item import InvoiceItem
        from app.models.client import Client
        from app.models.company import Company

        invoice = db.query(Invoice).filter(Invoice.id == UUID(invoice_id)).first()
        if not invoice:
            return {"status": "error", "message": "Invoice not found"}

        client = db.query(Client).filter(Client.id == invoice.client_id).first()
        company = db.query(Company).filter(Company.id == invoice.company_id).first()
        items = db.query(InvoiceItem).filter(
            InvoiceItem.invoice_id == invoice.id,
            InvoiceItem.is_active == True,
        ).order_by(InvoiceItem.sort_order).all()

        # Render the HTML template
        env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
        template = env.get_template("invoice_template.html")
        html_content = template.render(
            invoice=invoice,
            client=client,
            company=company,
            items=items,
        )

        # Generate PDF with WeasyPrint
        from weasyprint import HTML

        pdf_bytes = HTML(string=html_content).write_pdf()

        # Upload to S3
        pdf_key = f"invoices/{company.id}/{invoice.invoice_number}.pdf"
        try:
            import boto3

            s3 = boto3.client(
                "s3",
                region_name=settings.S3_REGION,
                aws_access_key_id=settings.S3_ACCESS_KEY_ID,
                aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
                endpoint_url=settings.S3_ENDPOINT_URL or None,
            )
            s3.put_object(
                Bucket=settings.S3_BUCKET_NAME,
                Key=pdf_key,
                Body=pdf_bytes,
                ContentType="application/pdf",
            )

            if settings.S3_ENDPOINT_URL:
                pdf_url = f"{settings.S3_ENDPOINT_URL}/{settings.S3_BUCKET_NAME}/{pdf_key}"
            else:
                pdf_url = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/{pdf_key}"

            invoice.pdf_url = pdf_url
            db.commit()

            logger.info(f"PDF generated and uploaded for invoice {invoice.invoice_number}")
            return {"status": "success", "pdf_url": pdf_url}

        except Exception as e:
            logger.warning(f"S3 upload failed, saving PDF locally: {e}")
            # Fallback: save locally
            local_dir = Path("/tmp/billing_pdfs")
            local_dir.mkdir(parents=True, exist_ok=True)
            local_path = local_dir / f"{invoice.invoice_number}.pdf"
            local_path.write_bytes(pdf_bytes)

            invoice.pdf_url = str(local_path)
            db.commit()

            return {"status": "success", "pdf_path": str(local_path), "note": "Saved locally (S3 unavailable)"}

    except Exception as exc:
        db.rollback()
        logger.error(f"Error generating PDF for invoice {invoice_id}: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@shared_task(
    bind=True,
    name="app.workers.tasks.process_recurring_invoices_task",
    max_retries=2,
    default_retry_delay=300,
    acks_late=True,
)
def process_recurring_invoices_task(self) -> dict:
    """Find recurring invoices due for regeneration and create new invoices."""
    db = get_db_session()
    try:
        from app.models.invoice import Invoice
        from app.models.invoice_item import InvoiceItem
        from app.models.company import Company

        today = date.today()

        recurring_invoices = db.query(Invoice).filter(
            Invoice.is_recurring == True,
            Invoice.next_recurring_date <= today,
            Invoice.is_active == True,
            Invoice.status.in_(["paid", "sent", "viewed"]),
        ).all()

        created_count = 0
        errors = []

        for source_invoice in recurring_invoices:
            try:
                company = db.query(Company).filter(Company.id == source_invoice.company_id).first()
                if not company:
                    continue

                # Generate new invoice number
                new_number = f"{company.invoice_prefix or 'INV'}-{company.next_invoice_number:06d}"
                company.next_invoice_number += 1

                # Calculate new dates based on recurring interval
                interval = source_invoice.recurring_interval or "monthly"
                if interval == "weekly":
                    delta = timedelta(weeks=1)
                elif interval == "biweekly":
                    delta = timedelta(weeks=2)
                elif interval == "monthly":
                    delta = timedelta(days=30)
                elif interval == "quarterly":
                    delta = timedelta(days=90)
                elif interval == "yearly":
                    delta = timedelta(days=365)
                else:
                    delta = timedelta(days=30)

                new_issue_date = today
                original_term_days = (source_invoice.due_date - source_invoice.issue_date).days
                new_due_date = new_issue_date + timedelta(days=max(original_term_days, 1))

                # Create the new invoice
                new_invoice = Invoice(
                    company_id=source_invoice.company_id,
                    client_id=source_invoice.client_id,
                    created_by=source_invoice.created_by,
                    invoice_number=new_number,
                    status="draft",
                    issue_date=new_issue_date,
                    due_date=new_due_date,
                    subtotal=source_invoice.subtotal,
                    discount_type=source_invoice.discount_type,
                    discount_value=source_invoice.discount_value,
                    discount_amount=source_invoice.discount_amount,
                    taxable_amount=source_invoice.taxable_amount,
                    cgst_amount=source_invoice.cgst_amount,
                    sgst_amount=source_invoice.sgst_amount,
                    igst_amount=source_invoice.igst_amount,
                    total_tax=source_invoice.total_tax,
                    total_amount=source_invoice.total_amount,
                    amount_paid=0,
                    amount_due=source_invoice.total_amount,
                    currency=source_invoice.currency,
                    notes=source_invoice.notes,
                    terms_and_conditions=source_invoice.terms_and_conditions,
                    is_recurring=True,
                    recurring_interval=source_invoice.recurring_interval,
                    next_recurring_date=today + delta,
                )
                db.add(new_invoice)
                db.flush()

                # Copy line items
                source_items = db.query(InvoiceItem).filter(
                    InvoiceItem.invoice_id == source_invoice.id,
                    InvoiceItem.is_active == True,
                ).all()

                for item in source_items:
                    new_item = InvoiceItem(
                        invoice_id=new_invoice.id,
                        product_id=item.product_id,
                        description=item.description,
                        hsn_sac_code=item.hsn_sac_code,
                        quantity=item.quantity,
                        unit=item.unit,
                        unit_price=item.unit_price,
                        discount_percent=item.discount_percent,
                        taxable_amount=item.taxable_amount,
                        gst_rate=item.gst_rate,
                        cgst_amount=item.cgst_amount,
                        sgst_amount=item.sgst_amount,
                        igst_amount=item.igst_amount,
                        total_amount=item.total_amount,
                        sort_order=item.sort_order,
                    )
                    db.add(new_item)

                # Update source invoice's next recurring date
                source_invoice.next_recurring_date = today + delta

                db.commit()
                created_count += 1

                # Queue PDF generation for the new invoice
                generate_pdf_task.delay(str(new_invoice.id))

                logger.info(f"Created recurring invoice {new_number} from {source_invoice.invoice_number}")

            except Exception as e:
                db.rollback()
                error_msg = f"Error creating recurring invoice from {source_invoice.invoice_number}: {e}"
                logger.error(error_msg)
                errors.append(error_msg)

        logger.info(f"Recurring invoices processed: {created_count} created, {len(errors)} errors")
        return {
            "status": "success",
            "created_count": created_count,
            "error_count": len(errors),
            "errors": errors,
        }

    except Exception as exc:
        db.rollback()
        logger.error(f"Error processing recurring invoices: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@shared_task(
    bind=True,
    name="app.workers.tasks.check_overdue_invoices_task",
    max_retries=2,
    default_retry_delay=300,
    acks_late=True,
)
def check_overdue_invoices_task(self) -> dict:
    """Check for overdue invoices and update their status. Optionally send notifications."""
    db = get_db_session()
    try:
        from app.models.invoice import Invoice
        from app.models.notification import Notification
        from app.models.user import User

        today = date.today()

        overdue_invoices = db.query(Invoice).filter(
            Invoice.due_date < today,
            Invoice.status.in_(["sent", "viewed", "partially_paid"]),
            Invoice.is_active == True,
        ).all()

        updated_count = 0

        for invoice in overdue_invoices:
            invoice.status = "overdue"

            # Create notification for the company owner/admin
            owner = db.query(User).filter(
                User.company_id == invoice.company_id,
                User.role.in_(["owner", "admin"]),
                User.is_active == True,
            ).first()

            if owner:
                notification = Notification(
                    company_id=invoice.company_id,
                    user_id=owner.id,
                    type="invoice_overdue",
                    title=f"Invoice {invoice.invoice_number} is overdue",
                    message=f"Invoice {invoice.invoice_number} with amount {invoice.currency} {invoice.amount_due} "
                            f"was due on {invoice.due_date}. Please follow up with the client.",
                    reference_type="invoice",
                    reference_id=invoice.id,
                )
                db.add(notification)

            updated_count += 1

        db.commit()

        logger.info(f"Overdue invoice check complete: {updated_count} invoices marked overdue")
        return {
            "status": "success",
            "overdue_count": updated_count,
        }

    except Exception as exc:
        db.rollback()
        logger.error(f"Error checking overdue invoices: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()
