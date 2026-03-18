import time
import uuid
from collections import defaultdict
from functools import wraps
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user


# ---------------------------------------------------------------------------
# Company extraction
# ---------------------------------------------------------------------------

async def get_current_company(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Extract the company associated with the authenticated user.
    Returns the Company ORM object.
    """
    from app.models.company import Company  # late import

    if current_user.company_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not associated with any company",
        )

    company = db.query(Company).filter(
        Company.id == current_user.company_id,
        Company.is_active.is_(True),
    ).first()

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found or deactivated",
        )
    return company


# ---------------------------------------------------------------------------
# Role requirement (decorator style)
# ---------------------------------------------------------------------------

def require_role(*allowed_roles: str) -> Callable:
    """
    Decorator for route functions that restricts access to specific roles.

    Usage:
        @router.get("/reports")
        @require_role("owner", "admin", "accountant")
        async def get_reports(current_user = Depends(get_current_user)):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if current_user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )
            if current_user.role.value not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions",
                )
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# ---------------------------------------------------------------------------
# In-memory rate limiter (use Redis in production for multi-process)
# ---------------------------------------------------------------------------

class RateLimiter:
    """
    Simple sliding-window rate limiter.

    Usage as a dependency:
        limiter = RateLimiter(max_requests=60, window_seconds=60)

        @router.get("/resource", dependencies=[Depends(limiter)])
        async def resource(): ...
    """

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    async def __call__(self, request: Request):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - self.window_seconds

        # Purge expired entries
        self._requests[client_ip] = [
            ts for ts in self._requests[client_ip] if ts > window_start
        ]

        if len(self._requests[client_ip]) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
            )

        self._requests[client_ip].append(now)


# Pre-configured limiters
default_rate_limiter = RateLimiter(max_requests=60, window_seconds=60)
strict_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
