"""Multiple invoice PDF templates — selectable by the user."""

# Shared HTML skeleton parts
_HEAD = """\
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
"""

_BANK_SECTION = """\
  {% if company.bank_name or company.upi_id %}
  <div class="bank-details">
    <h3>Payment Details</h3>
    <div class="bank-grid">
      {% if company.bank_name %}
      <div class="bank-col">
        <div class="bank-row"><span class="bl">Bank Name</span><span class="bv">{{ company.bank_name }}</span></div>
        {% if company.bank_account_name %}<div class="bank-row"><span class="bl">Account Name</span><span class="bv">{{ company.bank_account_name }}</span></div>{% endif %}
        {% if company.bank_account_number %}<div class="bank-row"><span class="bl">Account No.</span><span class="bv">{{ company.bank_account_number }}</span></div>{% endif %}
        {% if company.bank_ifsc_code %}<div class="bank-row"><span class="bl">IFSC Code</span><span class="bv">{{ company.bank_ifsc_code }}</span></div>{% endif %}
        {% if company.bank_branch %}<div class="bank-row"><span class="bl">Branch</span><span class="bv">{{ company.bank_branch }}</span></div>{% endif %}
        {% if company.bank_swift_code %}<div class="bank-row"><span class="bl">SWIFT</span><span class="bv">{{ company.bank_swift_code }}</span></div>{% endif %}
      </div>
      {% endif %}
      {% if company.upi_id %}
      <div class="bank-col">
        <div style="font-size:10px;color:#666;margin-bottom:4px;">UPI ID</div>
        <div style="font-size:14px;font-weight:700;">{{ company.upi_id }}</div>
      </div>
      {% endif %}
    </div>
  </div>
  {% endif %}
"""

_ITEMS_TABLE = """\
  <table>
    <thead><tr>
      <th style="width:5%">#</th>
      <th style="width:35%">Description</th>
      <th>HSN</th><th>Qty</th><th>Rate</th><th>GST%</th><th>Tax</th><th>Amount</th>
    </tr></thead>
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
"""

_TOTALS = """\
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
"""

_NOTES = """\
  {% if invoice.notes or invoice.terms %}
  <div class="notes">
    {% if invoice.notes %}<h3>Notes</h3><p>{{ invoice.notes }}</p>{% endif %}
    {% if invoice.terms %}<h3 style="margin-top:10px;">Terms & Conditions</h3><p>{{ invoice.terms }}</p>{% endif %}
  </div>
  {% endif %}
"""

_FOOTER = """\
  <div class="footer">
    <p>Thank you for your business!</p>
    <p>Generated on {{ generated_at }}</p>
  </div>
</div></body></html>
"""

# ═══════════════════════════════════════════════════════════════════
# TEMPLATE 1: CLASSIC BLUE (Default)
# ═══════════════════════════════════════════════════════════════════
TEMPLATE_CLASSIC = _HEAD + """
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:30px; padding-bottom:20px; border-bottom:3px solid #2563eb; }
  .company-info h1 { font-size:22px; color:#2563eb; margin-bottom:4px; }
  .company-info p { font-size:11px; color:#666; }
  .invoice-title { text-align:right; }
  .invoice-title h2 { font-size:28px; color:#2563eb; text-transform:uppercase; letter-spacing:2px; }
  .invoice-title .inv-num { font-size:14px; color:#666; margin-top:4px; }
  .meta { display:flex; justify-content:space-between; margin-bottom:30px; }
  .meta-block { width:48%; }
  .meta-block h3 { font-size:11px; text-transform:uppercase; color:#999; letter-spacing:1px; margin-bottom:6px; }
  .meta-block p { font-size:12px; margin-bottom:2px; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  thead th { background:#2563eb; color:#fff; padding:10px 12px; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; text-align:left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align:right; }
  tbody td { padding:10px 12px; border-bottom:1px solid #eee; font-size:12px; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align:right; }
  tbody tr:nth-child(even) { background:#f9fafb; }
  .totals { display:flex; justify-content:flex-end; margin-bottom:30px; }
  .totals-table { width:280px; }
  .totals-table .row { display:flex; justify-content:space-between; padding:6px 0; font-size:12px; }
  .totals-table .row.total { border-top:2px solid #2563eb; padding-top:10px; margin-top:6px; font-size:16px; font-weight:700; color:#2563eb; }
  .bank-details { margin-top:24px; padding:16px; background:#eff6ff; border-radius:6px; border:1px solid #dbeafe; }
  .bank-details h3 { font-size:11px; text-transform:uppercase; color:#2563eb; letter-spacing:1px; margin-bottom:10px; font-weight:700; }
  .bank-grid { display:flex; gap:30px; }
  .bank-col { flex:1; }
  .bank-row { margin-bottom:4px; font-size:11px; }
  .bl { color:#666; display:inline-block; width:110px; }
  .bv { font-weight:600; color:#333; }
  .notes { margin-top:20px; padding:16px; background:#f9fafb; border-radius:6px; }
  .notes h3 { font-size:11px; text-transform:uppercase; color:#999; margin-bottom:6px; }
  .notes p { font-size:11px; color:#666; }
  .footer { margin-top:40px; text-align:center; font-size:10px; color:#aaa; border-top:1px solid #eee; padding-top:12px; }
  .gst-badge { display:inline-block; background:#dbeafe; color:#2563eb; font-size:10px; padding:2px 8px; border-radius:4px; font-weight:600; }
</style></head><body><div class="container">
  <div class="header">
    <div class="company-info">
      <h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city %}<p>{{ company.city }}{% if company.state %}, {{ company.state }}{% endif %} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Ph: {{ company.phone }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title"><h2>Invoice</h2><div class="inv-num">#{{ invoice.invoice_number }}</div></div>
  </div>
  <div class="meta">
    <div class="meta-block"><h3>Bill To</h3>
      {% if client %}<p><strong>{{ client.name }}</strong></p>
      {% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}
      {% if client.city %}<p>{{ client.city }}{% if client.state %}, {{ client.state }}{% endif %} {{ client.pincode or '' }}</p>{% endif %}
      {% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}
      {% if client.email %}<p>{{ client.email }}</p>{% endif %}
      {% else %}<p>--</p>{% endif %}
    </div>
    <div class="meta-block" style="text-align:right;"><h3>Invoice Details</h3>
      <p><strong>Date:</strong> {{ invoice.issue_date }}</p>
      <p><strong>Due:</strong> {{ invoice.due_date }}</p>
      <p><strong>Status:</strong> {{ invoice.status | upper }}</p>
    </div>
  </div>
""" + _ITEMS_TABLE + _TOTALS + _BANK_SECTION + _NOTES + _FOOTER

# ═══════════════════════════════════════════════════════════════════
# TEMPLATE 2: MODERN PURPLE (Refrens-style)
# ═══════════════════════════════════════════════════════════════════
TEMPLATE_PURPLE = _HEAD + """
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:30px; padding-bottom:20px; border-bottom:3px solid #7D3BDF; }
  .company-info h1 { font-size:22px; color:#7D3BDF; margin-bottom:4px; }
  .company-info p { font-size:11px; color:#666; }
  .invoice-title { text-align:right; }
  .invoice-title h2 { font-size:28px; color:#7D3BDF; text-transform:uppercase; letter-spacing:2px; }
  .invoice-title .inv-num { font-size:14px; color:#666; margin-top:4px; }
  .meta { display:flex; justify-content:space-between; margin-bottom:30px; }
  .meta-block { width:48%; }
  .meta-block h3 { font-size:11px; text-transform:uppercase; color:#7D3BDF; letter-spacing:1px; margin-bottom:6px; font-weight:700; }
  .meta-block p { font-size:12px; margin-bottom:2px; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  thead th { background:linear-gradient(135deg, #7D3BDF, #5623A1); color:#fff; padding:10px 12px; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; text-align:left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align:right; }
  tbody td { padding:10px 12px; border-bottom:1px solid #eee; font-size:12px; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align:right; }
  tbody tr:nth-child(even) { background:#faf7ff; }
  .totals { display:flex; justify-content:flex-end; margin-bottom:30px; }
  .totals-table { width:280px; }
  .totals-table .row { display:flex; justify-content:space-between; padding:6px 0; font-size:12px; }
  .totals-table .row.total { border-top:2px solid #7D3BDF; padding-top:10px; margin-top:6px; font-size:16px; font-weight:700; color:#7D3BDF; }
  .bank-details { margin-top:24px; padding:16px; background:#f5f0ff; border-radius:8px; border:1px solid #ede0ff; }
  .bank-details h3 { font-size:11px; text-transform:uppercase; color:#7D3BDF; letter-spacing:1px; margin-bottom:10px; font-weight:700; }
  .bank-grid { display:flex; gap:30px; } .bank-col { flex:1; }
  .bank-row { margin-bottom:4px; font-size:11px; }
  .bl { color:#666; display:inline-block; width:110px; } .bv { font-weight:600; color:#333; }
  .notes { margin-top:20px; padding:16px; background:#faf7ff; border-radius:8px; }
  .notes h3 { font-size:11px; text-transform:uppercase; color:#7D3BDF; margin-bottom:6px; }
  .notes p { font-size:11px; color:#666; }
  .footer { margin-top:40px; text-align:center; font-size:10px; color:#aaa; border-top:1px solid #eee; padding-top:12px; }
  .gst-badge { display:inline-block; background:#ede0ff; color:#7D3BDF; font-size:10px; padding:2px 8px; border-radius:4px; font-weight:600; }
</style></head><body><div class="container">
  <div class="header">
    <div class="company-info">
      <h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city %}<p>{{ company.city }}{% if company.state %}, {{ company.state }}{% endif %} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Ph: {{ company.phone }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title"><h2>Invoice</h2><div class="inv-num">#{{ invoice.invoice_number }}</div></div>
  </div>
  <div class="meta">
    <div class="meta-block"><h3>Bill To</h3>
      {% if client %}<p><strong>{{ client.name }}</strong></p>
      {% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}
      {% if client.city %}<p>{{ client.city }}{% if client.state %}, {{ client.state }}{% endif %} {{ client.pincode or '' }}</p>{% endif %}
      {% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}
      {% if client.email %}<p>{{ client.email }}</p>{% endif %}{% else %}<p>--</p>{% endif %}
    </div>
    <div class="meta-block" style="text-align:right;"><h3>Invoice Details</h3>
      <p><strong>Date:</strong> {{ invoice.issue_date }}</p>
      <p><strong>Due:</strong> {{ invoice.due_date }}</p>
      <p><strong>Status:</strong> {{ invoice.status | upper }}</p>
    </div>
  </div>
""" + _ITEMS_TABLE + _TOTALS + _BANK_SECTION + _NOTES + _FOOTER

# ═══════════════════════════════════════════════════════════════════
# TEMPLATE 3: MINIMAL DARK
# ═══════════════════════════════════════════════════════════════════
TEMPLATE_DARK = _HEAD + """
  body { background:#1a1a2e; color:#e0e0e0; }
  .container { background:#16213e; padding:30px; border-radius:8px; }
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:30px; padding-bottom:20px; border-bottom:2px solid #0f3460; }
  .company-info h1 { font-size:22px; color:#e94560; margin-bottom:4px; }
  .company-info p { font-size:11px; color:#8899aa; }
  .invoice-title { text-align:right; }
  .invoice-title h2 { font-size:28px; color:#e94560; text-transform:uppercase; letter-spacing:2px; }
  .invoice-title .inv-num { font-size:14px; color:#8899aa; margin-top:4px; }
  .meta { display:flex; justify-content:space-between; margin-bottom:30px; }
  .meta-block { width:48%; }
  .meta-block h3 { font-size:11px; text-transform:uppercase; color:#e94560; letter-spacing:1px; margin-bottom:6px; font-weight:700; }
  .meta-block p { font-size:12px; margin-bottom:2px; color:#c0c0c0; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  thead th { background:#0f3460; color:#fff; padding:10px 12px; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; text-align:left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align:right; }
  tbody td { padding:10px 12px; border-bottom:1px solid #1a1a3e; font-size:12px; color:#c0c0c0; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align:right; }
  tbody tr:nth-child(even) { background:#1a1a3e; }
  .totals { display:flex; justify-content:flex-end; margin-bottom:30px; }
  .totals-table { width:280px; }
  .totals-table .row { display:flex; justify-content:space-between; padding:6px 0; font-size:12px; color:#c0c0c0; }
  .totals-table .row.total { border-top:2px solid #e94560; padding-top:10px; margin-top:6px; font-size:16px; font-weight:700; color:#e94560; }
  .bank-details { margin-top:24px; padding:16px; background:#1a1a3e; border-radius:6px; border:1px solid #0f3460; }
  .bank-details h3 { font-size:11px; text-transform:uppercase; color:#e94560; letter-spacing:1px; margin-bottom:10px; font-weight:700; }
  .bank-grid { display:flex; gap:30px; } .bank-col { flex:1; }
  .bank-row { margin-bottom:4px; font-size:11px; }
  .bl { color:#8899aa; display:inline-block; width:110px; } .bv { font-weight:600; color:#e0e0e0; }
  .notes { margin-top:20px; padding:16px; background:#1a1a3e; border-radius:6px; }
  .notes h3 { font-size:11px; text-transform:uppercase; color:#e94560; margin-bottom:6px; }
  .notes p { font-size:11px; color:#8899aa; }
  .footer { margin-top:40px; text-align:center; font-size:10px; color:#555; border-top:1px solid #0f3460; padding-top:12px; }
  .gst-badge { display:inline-block; background:#0f3460; color:#e94560; font-size:10px; padding:2px 8px; border-radius:4px; font-weight:600; }
</style></head><body><div class="container">
  <div class="header">
    <div class="company-info"><h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city %}<p>{{ company.city }}{% if company.state %}, {{ company.state }}{% endif %} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Ph: {{ company.phone }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title"><h2>Invoice</h2><div class="inv-num">#{{ invoice.invoice_number }}</div></div>
  </div>
  <div class="meta">
    <div class="meta-block"><h3>Bill To</h3>
      {% if client %}<p><strong>{{ client.name }}</strong></p>{% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}{% if client.city %}<p>{{ client.city }}{% if client.state %}, {{ client.state }}{% endif %} {{ client.pincode or '' }}</p>{% endif %}{% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}{% if client.email %}<p>{{ client.email }}</p>{% endif %}{% else %}<p>--</p>{% endif %}
    </div>
    <div class="meta-block" style="text-align:right;"><h3>Invoice Details</h3><p><strong>Date:</strong> {{ invoice.issue_date }}</p><p><strong>Due:</strong> {{ invoice.due_date }}</p><p><strong>Status:</strong> {{ invoice.status | upper }}</p></div>
  </div>
""" + _ITEMS_TABLE + _TOTALS + _BANK_SECTION + _NOTES + _FOOTER

# ═══════════════════════════════════════════════════════════════════
# TEMPLATE 4: ELEGANT GREEN
# ═══════════════════════════════════════════════════════════════════
TEMPLATE_GREEN = _HEAD + """
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:30px; padding-bottom:20px; border-bottom:3px solid #059669; }
  .company-info h1 { font-size:22px; color:#059669; margin-bottom:4px; }
  .company-info p { font-size:11px; color:#666; }
  .invoice-title { text-align:right; }
  .invoice-title h2 { font-size:28px; color:#059669; text-transform:uppercase; letter-spacing:2px; }
  .invoice-title .inv-num { font-size:14px; color:#666; margin-top:4px; }
  .meta { display:flex; justify-content:space-between; margin-bottom:30px; }
  .meta-block { width:48%; } .meta-block h3 { font-size:11px; text-transform:uppercase; color:#059669; letter-spacing:1px; margin-bottom:6px; font-weight:700; } .meta-block p { font-size:12px; margin-bottom:2px; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  thead th { background:#059669; color:#fff; padding:10px 12px; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; text-align:left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align:right; }
  tbody td { padding:10px 12px; border-bottom:1px solid #eee; font-size:12px; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align:right; }
  tbody tr:nth-child(even) { background:#f0fdf4; }
  .totals { display:flex; justify-content:flex-end; margin-bottom:30px; }
  .totals-table { width:280px; } .totals-table .row { display:flex; justify-content:space-between; padding:6px 0; font-size:12px; }
  .totals-table .row.total { border-top:2px solid #059669; padding-top:10px; margin-top:6px; font-size:16px; font-weight:700; color:#059669; }
  .bank-details { margin-top:24px; padding:16px; background:#f0fdf4; border-radius:6px; border:1px solid #bbf7d0; }
  .bank-details h3 { font-size:11px; text-transform:uppercase; color:#059669; letter-spacing:1px; margin-bottom:10px; font-weight:700; }
  .bank-grid { display:flex; gap:30px; } .bank-col { flex:1; }
  .bank-row { margin-bottom:4px; font-size:11px; }
  .bl { color:#666; display:inline-block; width:110px; } .bv { font-weight:600; color:#333; }
  .notes { margin-top:20px; padding:16px; background:#f0fdf4; border-radius:6px; }
  .notes h3 { font-size:11px; text-transform:uppercase; color:#059669; margin-bottom:6px; } .notes p { font-size:11px; color:#666; }
  .footer { margin-top:40px; text-align:center; font-size:10px; color:#aaa; border-top:1px solid #eee; padding-top:12px; }
  .gst-badge { display:inline-block; background:#d1fae5; color:#059669; font-size:10px; padding:2px 8px; border-radius:4px; font-weight:600; }
</style></head><body><div class="container">
  <div class="header">
    <div class="company-info"><h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city %}<p>{{ company.city }}{% if company.state %}, {{ company.state }}{% endif %} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Ph: {{ company.phone }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title"><h2>Invoice</h2><div class="inv-num">#{{ invoice.invoice_number }}</div></div>
  </div>
  <div class="meta">
    <div class="meta-block"><h3>Bill To</h3>{% if client %}<p><strong>{{ client.name }}</strong></p>{% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}{% if client.city %}<p>{{ client.city }}{% if client.state %}, {{ client.state }}{% endif %} {{ client.pincode or '' }}</p>{% endif %}{% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}{% if client.email %}<p>{{ client.email }}</p>{% endif %}{% else %}<p>--</p>{% endif %}</div>
    <div class="meta-block" style="text-align:right;"><h3>Details</h3><p><strong>Date:</strong> {{ invoice.issue_date }}</p><p><strong>Due:</strong> {{ invoice.due_date }}</p><p><strong>Status:</strong> {{ invoice.status | upper }}</p></div>
  </div>
""" + _ITEMS_TABLE + _TOTALS + _BANK_SECTION + _NOTES + _FOOTER

# ═══════════════════════════════════════════════════════════════════
# TEMPLATE 5: WARM ORANGE
# ═══════════════════════════════════════════════════════════════════
TEMPLATE_ORANGE = _HEAD + """
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:30px; padding-bottom:20px; border-bottom:3px solid #ea580c; }
  .company-info h1 { font-size:22px; color:#ea580c; margin-bottom:4px; } .company-info p { font-size:11px; color:#666; }
  .invoice-title { text-align:right; } .invoice-title h2 { font-size:28px; color:#ea580c; text-transform:uppercase; letter-spacing:2px; }
  .invoice-title .inv-num { font-size:14px; color:#666; margin-top:4px; }
  .meta { display:flex; justify-content:space-between; margin-bottom:30px; }
  .meta-block { width:48%; } .meta-block h3 { font-size:11px; text-transform:uppercase; color:#ea580c; letter-spacing:1px; margin-bottom:6px; font-weight:700; } .meta-block p { font-size:12px; margin-bottom:2px; }
  table { width:100%; border-collapse:collapse; margin-bottom:20px; }
  thead th { background:linear-gradient(135deg, #ea580c, #c2410c); color:#fff; padding:10px 12px; font-size:11px; text-transform:uppercase; letter-spacing:0.5px; text-align:left; }
  thead th:last-child, thead th:nth-child(n+3) { text-align:right; }
  tbody td { padding:10px 12px; border-bottom:1px solid #eee; font-size:12px; }
  tbody td:last-child, tbody td:nth-child(n+3) { text-align:right; }
  tbody tr:nth-child(even) { background:#fff7ed; }
  .totals { display:flex; justify-content:flex-end; margin-bottom:30px; }
  .totals-table { width:280px; } .totals-table .row { display:flex; justify-content:space-between; padding:6px 0; font-size:12px; }
  .totals-table .row.total { border-top:2px solid #ea580c; padding-top:10px; margin-top:6px; font-size:16px; font-weight:700; color:#ea580c; }
  .bank-details { margin-top:24px; padding:16px; background:#fff7ed; border-radius:6px; border:1px solid #fed7aa; }
  .bank-details h3 { font-size:11px; text-transform:uppercase; color:#ea580c; letter-spacing:1px; margin-bottom:10px; font-weight:700; }
  .bank-grid { display:flex; gap:30px; } .bank-col { flex:1; }
  .bank-row { margin-bottom:4px; font-size:11px; }
  .bl { color:#666; display:inline-block; width:110px; } .bv { font-weight:600; color:#333; }
  .notes { margin-top:20px; padding:16px; background:#fff7ed; border-radius:6px; }
  .notes h3 { font-size:11px; text-transform:uppercase; color:#ea580c; margin-bottom:6px; } .notes p { font-size:11px; color:#666; }
  .footer { margin-top:40px; text-align:center; font-size:10px; color:#aaa; border-top:1px solid #eee; padding-top:12px; }
  .gst-badge { display:inline-block; background:#ffedd5; color:#ea580c; font-size:10px; padding:2px 8px; border-radius:4px; font-weight:600; }
</style></head><body><div class="container">
  <div class="header">
    <div class="company-info"><h1>{{ company.name }}</h1>
      {% if company.address_line1 %}<p>{{ company.address_line1 }}{% if company.address_line2 %}, {{ company.address_line2 }}{% endif %}</p>{% endif %}
      {% if company.city %}<p>{{ company.city }}{% if company.state %}, {{ company.state }}{% endif %} {{ company.pincode or '' }}</p>{% endif %}
      {% if company.phone %}<p>Ph: {{ company.phone }}</p>{% endif %}
      {% if company.gst_number %}<p>GSTIN: <span class="gst-badge">{{ company.gst_number }}</span></p>{% endif %}
    </div>
    <div class="invoice-title"><h2>Invoice</h2><div class="inv-num">#{{ invoice.invoice_number }}</div></div>
  </div>
  <div class="meta">
    <div class="meta-block"><h3>Bill To</h3>{% if client %}<p><strong>{{ client.name }}</strong></p>{% if client.billing_address %}<p>{{ client.billing_address }}</p>{% endif %}{% if client.city %}<p>{{ client.city }}{% if client.state %}, {{ client.state }}{% endif %} {{ client.pincode or '' }}</p>{% endif %}{% if client.gst_number %}<p>GSTIN: {{ client.gst_number }}</p>{% endif %}{% if client.email %}<p>{{ client.email }}</p>{% endif %}{% else %}<p>--</p>{% endif %}</div>
    <div class="meta-block" style="text-align:right;"><h3>Details</h3><p><strong>Date:</strong> {{ invoice.issue_date }}</p><p><strong>Due:</strong> {{ invoice.due_date }}</p><p><strong>Status:</strong> {{ invoice.status | upper }}</p></div>
  </div>
""" + _ITEMS_TABLE + _TOTALS + _BANK_SECTION + _NOTES + _FOOTER


# ═══════════════════════════════════════════════════════════════════
# Template registry
# ═══════════════════════════════════════════════════════════════════
TEMPLATES = {
    "classic": {"name": "Classic Blue", "template": TEMPLATE_CLASSIC, "color": "#2563eb"},
    "purple": {"name": "Modern Purple", "template": TEMPLATE_PURPLE, "color": "#7D3BDF"},
    "dark": {"name": "Minimal Dark", "template": TEMPLATE_DARK, "color": "#e94560"},
    "green": {"name": "Elegant Green", "template": TEMPLATE_GREEN, "color": "#059669"},
    "orange": {"name": "Warm Orange", "template": TEMPLATE_ORANGE, "color": "#ea580c"},
}

def get_template(theme: str = "classic") -> str:
    """Return the HTML template string for the given theme key."""
    entry = TEMPLATES.get(theme, TEMPLATES["classic"])
    return entry["template"]
