from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
    UserUpdate,
)
from app.schemas.company import (
    CompanyCreate,
    CompanyResponse,
    CompanyStats,
    CompanyUpdate,
    MonthlyRevenue,
    RecentInvoice,
)
from app.schemas.client import (
    ClientCreate,
    ClientListResponse,
    ClientResponse,
    ClientUpdate,
)
from app.schemas.product import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductType,
    ProductUpdate,
)
from app.schemas.invoice import (
    DiscountType,
    InvoiceCreate,
    InvoiceItemCreate,
    InvoiceItemResponse,
    InvoiceListResponse,
    InvoicePaymentSummary,
    InvoiceResponse,
    InvoiceSendRequest,
    InvoiceStatus,
    InvoiceType,
    InvoiceUpdate,
    RecurringInterval,
)
from app.schemas.payment import (
    PaymentCreate,
    PaymentListResponse,
    PaymentMethod,
    PaymentResponse,
    PaymentUpdate,
)
from app.schemas.report import (
    AgingReport,
    ClientRevenueData,
    ClientRevenueReport,
    GSTInvoiceEntry,
    GSTReport,
    OutstandingInvoice,
    OutstandingReport,
    ProfitLossReport,
    RevenuePeriodData,
    RevenueReport,
)
from app.schemas.notification import (
    NotificationResponse,
    NotificationType,
)
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AIInvoiceRequest,
    BusinessInsight,
    InsightPriority,
    PaymentPrediction,
    RevenueForecast,
    RiskLevel,
)

__all__ = [
    # Auth
    "SignupRequest",
    "LoginRequest",
    "TokenResponse",
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
    "UserResponse",
    "UserUpdate",
    # Company
    "CompanyCreate",
    "CompanyUpdate",
    "CompanyResponse",
    "CompanyStats",
    "MonthlyRevenue",
    "RecentInvoice",
    # Client
    "ClientCreate",
    "ClientUpdate",
    "ClientResponse",
    "ClientListResponse",
    # Product
    "ProductType",
    "ProductCreate",
    "ProductUpdate",
    "ProductResponse",
    "ProductListResponse",
    # Invoice
    "InvoiceType",
    "InvoiceStatus",
    "DiscountType",
    "RecurringInterval",
    "InvoiceItemCreate",
    "InvoiceItemResponse",
    "InvoiceCreate",
    "InvoiceUpdate",
    "InvoiceResponse",
    "InvoiceListResponse",
    "InvoicePaymentSummary",
    "InvoiceSendRequest",
    # Payment
    "PaymentMethod",
    "PaymentCreate",
    "PaymentUpdate",
    "PaymentResponse",
    "PaymentListResponse",
    # Report
    "RevenuePeriodData",
    "RevenueReport",
    "OutstandingInvoice",
    "OutstandingReport",
    "ClientRevenueData",
    "ClientRevenueReport",
    "GSTInvoiceEntry",
    "GSTReport",
    "ProfitLossReport",
    "AgingReport",
    # Notification
    "NotificationType",
    "NotificationResponse",
    # AI
    "AIInvoiceRequest",
    "AIChatRequest",
    "AIChatResponse",
    "RiskLevel",
    "PaymentPrediction",
    "RevenueForecast",
    "InsightPriority",
    "BusinessInsight",
]
