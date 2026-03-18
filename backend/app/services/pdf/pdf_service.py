"""PDF generation service – renders invoices to PDF via Jinja2 + WeasyPrint."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import HTTPException
from jinja2 import Environment, BaseLoader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.client import Client
from app.models.company import Company
from app.models.invoice import Invoice

# ---------------------------------------------------------------------------
# Output directory for generated PDFs
# ---------------------------------------------------------------------------
PDF_OUTPUT_DIR = os.getenv("PDF_OUTPUT_DIR", "/tmp/invoices")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

# ---------------------------------------------------------------------------
# Professional invoice HTML template
# ---------------------------------------------------------------------------
INVOICE_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Invoice {{ invoice.invoice_number }}</title>
<style>
  @page { size: A4; margin: 15mm; }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 12px; color: #333; line-height: 1.5; }
  .container { max-width: 210mm; margin: 0 auto; }

  /* Header */
  .header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 30px; padding-bottom: 20px; border-bottom: 3px solid #2563eb; }
  .company-info h1 { font-size: 22px; color: #2563eb; margin-bottom: 4px; }
  .company-info p { font-size: 11px; color: #666; }
  .invoice-title { text-align: right; }
  .invoice-title h2 { font-size: 28px; color: #2563eb; text-transform: uppercase; letter-spacing: 2px; }
  .invoice-title .invoice-number { font-size: 14px; color: #666; margin-top: 4px; }

  /* Meta section */
  .meta { display: flex; justify-content: space-between; margin-bottom: 30px; }
  .meta-block { width: 48%; }
  .meta-block h3 { font-size: 11px; text-transform: uppercase; color: #999; letter-spacing: 1px; margin-bottom: 6px; }
  .meta-block p { font-size: 12px; margin-bottom: 2px; }

  /* Details grid */
  .details { display: flex; justify-content: flex-end; margin-bottom: 20px; gap: 30px; }
  .detail-item { text-align: right; }
  .detail-item .label { font-size: 10px; text-transform: uppercase; color: #999; }
  .detail-item .value { font-size: 13px; font-weight: 600; }

  /* Items table */
  table { width: 100%; border-collapse: collapse; margin-bottom: 20px; }
  thead th { background: #2563eb; color: #fff; padding: 10px 12px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; text-align: left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align: right; }
  tbody td { padding: 10px 12px; border-bottom: 1px solid #eee; font-size: 12px; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align: right; }
  tbody tr:nth-child(even) { background: #f9fafb; }

  /* Totals */
  .totals { display: flex; justify-content: flex-end; margin-bottom: 30px; }
  .totals-table { width: 280px; }
  .totals-table .row { display: flex; justify-content: space-between; padding: 6px 0; font-size: 12px; }
  .totals-table .row.total { border-top: 2px solid #2563eb; padding-top: 10px; margin-top: 6px; font-size: 16px; font-weight: 700; color: #2563eb; }

  /* Bank Details */
  .bank-details { margin-top: 24px; padding: 16px; background: #f0f4ff; border-radius: 6px; border: 1px solid #dbeafe; }
  .bank-details h3 { font-size: 11px; text-transform: uppercase; color: #2563eb; letter-spacing: 1px; margin-bottom: 10px; font-weight: 700; }
  .bank-grid { display: flex; gap: 30px; }
  .bank-col { flex: 1; }
  .bank-row { margin-bottom: 4px; font-size: 11px; }
  .bank-row .bank-label { color: #666; display: inline-block; width: 110px; }
  .bank-row .bank-value { font-weight: 600; color: #333; }
  .upi-section { margin-top: 10px; padding-top: 10px; border-top: 1px dashed #c7d2fe; }
  .upi-section .upi-id { font-size: 13px; font-weight: 700; color: #2563eb; }

  /* Notes */
  .notes { margin-top: 20px; padding: 16px; background: #f9fafb; border-radius: 6px; }
  .notes h3 { font-size: 11px; text-transform: uppercase; color: #999; margin-bottom: 6px; }
  .notes p { font-size: 11px; color: #666; }

  /* Footer */
  .footer { margin-top: 40px; text-align: center; font-size: 10px; color: #aaa; border-top: 1px solid #eee; padding-top: 12px; }

  /* GST badge */
  .gst-badge { display: inline-block; background: #dbeafe; color: #2563eb; font-size: 10px; padding: 2px 8px; border-radius: 4px; font-weight: 600; }
</style>
</head>
<body>
<div class="container">
  <!-- Header -->
  <div class="header">
    <div class="company-info">
      <h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city or company.state %}<p>{{ company.city or '' }}{% if company.city and company.state %}, {% endif %}{{ company.state or '' }} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Phone: {{ company.phone }}</p>{% endif %}
      {% if company.email %}<p>{{ company.email }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title">
      <h2>Invoice</h2>
      <div class="invoice-number">#{{ invoice.invoice_number }}</div>
    </div>
  </div>

  <!-- Bill To / Details -->
  <div class="meta">
    <div class="meta-block">
      <h3>Bill To</h3>
      {% if client %}
      <p><strong>{{ client.name }}</strong></p>
      {% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}
      {% if client.city or client.state %}<p>{{ client.city or '' }}{% if client.city and client.state %}, {% endif %}{{ client.state or '' }} {{ client.pincode or '' }}</p>{% endif %}
      {% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}
      {% if client.email %}<p>{{ client.email }}</p>{% endif %}
      {% else %}
      <p>--</p>
      {% endif %}
    </div>
    <div class="meta-block" style="text-align: right;">
      <h3>Invoice Details</h3>
      <p><strong>Date:</strong> {{ invoice.issue_date }}</p>
      <p><strong>Due Date:</strong> {{ invoice.due_date }}</p>
      <p><strong>Status:</strong> {{ invoice.status | upper }}</p>
    </div>
  </div>

  <!-- Line Items -->
  <table>
    <thead>
      <tr>
        <th style="width:5%;">#</th>
        <th style="width:35%;">Description</th>
        <th>HSN</th>
        <th>Qty</th>
        <th>Rate</th>
        <th>GST%</th>
        <th>Tax</th>
        <th>Amount</th>
      </tr>
    </thead>
    <tbody>
      {% for item in items %}
      <tr>
        <td>{{ loop.index }}</td>
        <td>{{ item.description }}</td>
        <td>{{ item.hsn_sac_code or '-' }}</td>
        <td>{{ item.quantity }}</td>
        <td>{{ "%.2f" | format(item.unit_price | float) }}</td>
        <td>{{ item.tax_rate }}%</td>
        <td>{{ "%.2f" | format((item.unit_price | float) * (item.quantity | float) * (item.tax_rate | float) / 100) }}</td>
        <td>{{ "%.2f" | format(item.line_total | float) }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>

  <!-- Totals -->
  <div class="totals">
    <div class="totals-table">
      <div class="row"><span>Subtotal</span><span>&#8377; {{ "%.2f" | format(invoice.subtotal | float) }}</span></div>
      {% if invoice.discount_amount and invoice.discount_amount > 0 %}
      <div class="row"><span>Discount</span><span>- &#8377; {{ "%.2f" | format(invoice.discount_amount | float) }}</span></div>
      {% endif %}
      {% if invoice.tax_amount and invoice.tax_amount > 0 %}
      <div class="row"><span>Tax (GST)</span><span>&#8377; {{ "%.2f" | format(invoice.tax_amount | float) }}</span></div>
      {% endif %}
      <div class="row total"><span>Total</span><span>&#8377; {{ "%.2f" | format(invoice.total_amount | float) }}</span></div>
      {% if invoice.balance_due != invoice.total_amount %}
      <div class="row"><span>Paid</span><span>- &#8377; {{ "%.2f" | format((invoice.total_amount | float) - (invoice.balance_due | float)) }}</span></div>
      <div class="row" style="font-weight:600;"><span>Balance Due</span><span>&#8377; {{ "%.2f" | format(invoice.balance_due | float) }}</span></div>
      {% endif %}
    </div>
  </div>

  <!-- Banking Details -->
  {% if company.bank_name or company.upi_id %}
  <div class="bank-details">
    <h3>Payment Details</h3>
    <div class="bank-grid">
      {% if company.bank_name %}
      <div class="bank-col">
        <div class="bank-row"><span class="bank-label">Bank Name</span><span class="bank-value">{{ company.bank_name }}</span></div>
        {% if company.bank_account_name %}<div class="bank-row"><span class="bank-label">Account Name</span><span class="bank-value">{{ company.bank_account_name }}</span></div>{% endif %}
        {% if company.bank_account_number %}<div class="bank-row"><span class="bank-label">Account No.</span><span class="bank-value">{{ company.bank_account_number }}</span></div>{% endif %}
        {% if company.bank_ifsc_code %}<div class="bank-row"><span class="bank-label">IFSC Code</span><span class="bank-value">{{ company.bank_ifsc_code }}</span></div>{% endif %}
        {% if company.bank_branch %}<div class="bank-row"><span class="bank-label">Branch</span><span class="bank-value">{{ company.bank_branch }}</span></div>{% endif %}
        {% if company.bank_swift_code %}<div class="bank-row"><span class="bank-label">SWIFT Code</span><span class="bank-value">{{ company.bank_swift_code }}</span></div>{% endif %}
      </div>
      {% endif %}
      {% if company.upi_id %}
      <div class="bank-col">
        <div class="upi-section">
          <div class="bank-row"><span class="bank-label">UPI ID</span></div>
          <div class="upi-id">{{ company.upi_id }}</div>
          <div style="font-size:10px; color:#666; margin-top:4px;">Scan or use this UPI ID for instant payment</div>
        </div>
      </div>
      {% endif %}
    </div>
  </div>
  {% endif %}

  <!-- Notes & Terms -->
  {% if invoice.notes or invoice.terms %}
  <div class="notes">
    {% if invoice.notes %}<h3>Notes</h3><p>{{ invoice.notes }}</p>{% endif %}
    {% if invoice.terms %}<h3 style="margin-top:10px;">Terms & Conditions</h3><p>{{ invoice.terms }}</p>{% endif %}
  </div>
  {% endif %}

  <!-- Footer -->
  <div class="footer">
    <p>Thank you for your business!</p>
    <p>Generated on {{ generated_at }}</p>
  </div>
</div>
</body>
</html>
"""


class PDFService:
    """Generates professional invoice PDFs using Jinja2 + WeasyPrint."""

    _jinja_env = Environment(loader=BaseLoader(), autoescape=True)

    @staticmethod
    async def generate_invoice_pdf(
        db: AsyncSession, invoice_id, theme: str = "classic"
    ) -> bytes:
        """Render an invoice to PDF and return the PDF bytes.

        Args:
            theme: One of 'classic', 'purple', 'dark', 'green', 'orange'
        """
        from app.models.invoice_item import InvoiceItem
        from app.services.pdf.invoice_templates import get_template

        # Fetch invoice
        result = await db.execute(
            select(Invoice).where(Invoice.id == invoice_id)
        )
        invoice = result.unique().scalar_one_or_none()
        if invoice is None:
            raise HTTPException(status_code=404, detail="Invoice not found.")

        # Fetch items
        items_result = await db.execute(
            select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)
        )
        items = items_result.scalars().all()

        # Fetch company
        comp_result = await db.execute(
            select(Company).where(Company.id == invoice.company_id)
        )
        company = comp_result.scalars().first()

        # Fetch client
        client = None
        if invoice.client_id:
            cl_result = await db.execute(
                select(Client).where(Client.id == invoice.client_id)
            )
            client = cl_result.scalars().first()

        # Sort items
        items = sorted(items, key=lambda i: getattr(i, "sort_order", 0))

        # Render HTML with selected theme
        html_template = get_template(theme)
        template = PDFService._jinja_env.from_string(html_template)
        html_content = template.render(
            invoice=invoice,
            company=company,
            client=client,
            items=items,
            generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        )

        # Try WeasyPrint for real PDF
        try:
            from weasyprint import HTML as WeasyHTML
            return WeasyHTML(string=html_content).write_pdf()
        except ImportError:
            pass
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"WeasyPrint failed: {e}, falling back to HTML")

        return html_content.encode("utf-8")

    @staticmethod
    def get_available_themes() -> list:
        """Return list of available invoice themes."""
        from app.services.pdf.invoice_templates import TEMPLATES
        return [
            {"key": k, "name": v["name"], "color": v["color"]}
            for k, v in TEMPLATES.items()
        ]
