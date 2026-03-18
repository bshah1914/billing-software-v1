import logging
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import engine, Base

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Global Redis connection
# ---------------------------------------------------------------------------
redis_client: aioredis.Redis | None = None


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client

    # --- Startup ---
    logger.info("Starting up: creating database tables if needed...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Starting up: connecting to Redis...")
    try:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        await redis_client.ping()
        logger.info("Redis connection established.")
    except Exception as exc:
        logger.warning("Redis connection failed (%s). Continuing without Redis.", exc)
        redis_client = None

    yield

    # --- Shutdown ---
    if redis_client:
        await redis_client.close()
        logger.info("Redis connection closed.")

    await engine.dispose()
    logger.info("Database engine disposed.")


# ---------------------------------------------------------------------------
# Application instance
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
)


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"])
async def health_check():
    redis_ok = False
    if redis_client:
        try:
            await redis_client.ping()
            redis_ok = True
        except Exception:
            redis_ok = False

    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "redis": "connected" if redis_ok else "disconnected",
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


# ---------------------------------------------------------------------------
# Route includes
# ---------------------------------------------------------------------------
from app.api.routes.auth import router as auth_router
from app.api.routes.companies import router as companies_router
from app.api.routes.users import router as users_router
from app.api.routes.clients import router as clients_router
from app.api.routes.products import router as products_router
from app.api.routes.invoices import router as invoices_router
from app.api.routes.payments import router as payments_router
from app.api.routes.reports import router as reports_router
from app.api.routes.ai_assistant import router as ai_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.client_portal import router as portal_router
from app.api.routes.purchase_orders import router as purchase_orders_router
from app.api.routes.delivery_challans import router as delivery_challans_router
from app.api.routes.expenses import router as expenses_router
from app.api.routes.quotations import router as quotations_router
from app.api.routes.credit_notes import router as credit_notes_router
from app.api.routes.proforma_invoices import router as proforma_invoices_router
from app.api.routes.inventory import router as inventory_router
from app.api.routes.leads import router as leads_router
from app.api.routes.currencies import router as currencies_router

app.include_router(auth_router, prefix="/api/v1")
app.include_router(companies_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(clients_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(invoices_router, prefix="/api/v1")
app.include_router(payments_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(portal_router, prefix="/api/v1")
app.include_router(purchase_orders_router, prefix="/api/v1")
app.include_router(delivery_challans_router, prefix="/api/v1")
app.include_router(expenses_router, prefix="/api/v1")
app.include_router(quotations_router, prefix="/api/v1")
app.include_router(credit_notes_router, prefix="/api/v1")
app.include_router(proforma_invoices_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(leads_router, prefix="/api/v1")
app.include_router(currencies_router, prefix="/api/v1")
