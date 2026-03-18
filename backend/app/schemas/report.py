from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RevenuePeriodData(BaseModel):
    period: str
    amount: Decimal


class RevenueReport(BaseModel):
    period: str
    data: list[RevenuePeriodData]


class OutstandingInvoice(BaseModel):
    id: UUID
    invoice_number: str
    client_name: str
    amount_due: Decimal
    due_date: date
    days_overdue: int = 0


class OutstandingReport(BaseModel):
    total_outstanding: Decimal = Field(default=Decimal("0.00"))
    overdue_count: int = 0
    invoices: list[OutstandingInvoice] = []


class ClientRevenueData(BaseModel):
    client_name: str
    revenue: Decimal
    invoice_count: int


class ClientRevenueReport(BaseModel):
    clients: list[ClientRevenueData] = []


class GSTInvoiceEntry(BaseModel):
    id: UUID
    invoice_number: str
    client_name: str
    taxable_amount: Decimal
    cgst_amount: Decimal
    sgst_amount: Decimal
    igst_amount: Decimal
    total_tax: Decimal
    invoice_date: date


class GSTReport(BaseModel):
    period: str
    cgst_total: Decimal = Field(default=Decimal("0.00"))
    sgst_total: Decimal = Field(default=Decimal("0.00"))
    igst_total: Decimal = Field(default=Decimal("0.00"))
    invoices: list[GSTInvoiceEntry] = []


class ProfitLossReport(BaseModel):
    period: str
    revenue: Decimal = Field(default=Decimal("0.00"))
    expenses: Decimal = Field(default=Decimal("0.00"))
    profit: Decimal = Field(default=Decimal("0.00"))


class AgingReport(BaseModel):
    current: Decimal = Field(default=Decimal("0.00"))
    days_1_30: Decimal = Field(default=Decimal("0.00"))
    days_31_60: Decimal = Field(default=Decimal("0.00"))
    days_61_90: Decimal = Field(default=Decimal("0.00"))
    days_90_plus: Decimal = Field(default=Decimal("0.00"))
