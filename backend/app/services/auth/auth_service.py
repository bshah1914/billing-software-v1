"""Authentication service for signup, login, token management, and password reset."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.company import Company
from app.models.user import User

# ---------------------------------------------------------------------------
# Configuration – in production these come from app.core.config / settings
# ---------------------------------------------------------------------------
SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
REFRESH_TOKEN_EXPIRE_DAYS: int = 7
RESET_TOKEN_EXPIRE_MINUTES: int = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _create_token(data: Dict[str, Any], expires_delta: timedelta) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.now(timezone.utc) + expires_delta
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _create_access_token(user_id: int, company_id: int, role: str) -> str:
    return _create_token(
        {"sub": str(user_id), "company_id": company_id, "role": role, "type": "access"},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def _create_refresh_token(user_id: int) -> str:
    return _create_token(
        {"sub": str(user_id), "type": "refresh"},
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )


class AuthService:
    """Handles authentication, token lifecycle, and password management."""

    # ------------------------------------------------------------------
    # Signup
    # ------------------------------------------------------------------
    @staticmethod
    async def signup(db: AsyncSession, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new company and its owner user, returning JWT tokens.

        ``data`` must contain at minimum:
        - company_name: str
        - name: str
        - email: str
        - password: str

        Optional company fields: gstin, address, state, phone, logo_url.
        """
        # Check for duplicate email
        result = await db.execute(select(User).where(User.email == data["email"]))
        if result.scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )

        # Create company
        company = Company(
            name=data["company_name"],
            gstin=data.get("gstin"),
            address=data.get("address"),
            state=data.get("state"),
            phone=data.get("phone"),
            logo_url=data.get("logo_url"),
        )
        db.add(company)
        await db.flush()  # get company.id

        # Create owner user
        user = User(
            company_id=company.id,
            name=data["name"],
            email=data["email"],
            password_hash=_hash_password(data["password"]),
            role="owner",
            is_active=True,
        )
        db.add(user)
        await db.flush()

        await db.commit()
        await db.refresh(user)
        await db.refresh(company)

        access_token = _create_access_token(user.id, company.id, user.role)
        refresh_token = _create_refresh_token(user.id)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "company_id": company.id,
            },
        }

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------
    @staticmethod
    async def login(db: AsyncSession, email: str, password: str) -> Dict[str, Any]:
        """Authenticate a user by email + password and return JWT tokens."""
        result = await db.execute(select(User).where(User.email == email))
        user: Optional[User] = result.scalars().first()

        if user is None or not _verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated. Contact your administrator.",
            )

        access_token = _create_access_token(user.id, user.company_id, user.role)
        refresh_token = _create_refresh_token(user.id)

        # Update last login timestamp
        user.last_login = datetime.now(timezone.utc)
        await db.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "company_id": user.company_id,
            },
        }

    # ------------------------------------------------------------------
    # Refresh token
    # ------------------------------------------------------------------
    @staticmethod
    async def refresh_token(db: AsyncSession, token: str) -> Dict[str, Any]:
        """Validate a refresh token and return a fresh access + refresh pair."""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            if payload.get("type") != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token type.",
                )
            user_id = int(payload["sub"])
        except (JWTError, KeyError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            ) from exc

        result = await db.execute(select(User).where(User.id == user_id))
        user: Optional[User] = result.scalars().first()

        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive.",
            )

        new_access = _create_access_token(user.id, user.company_id, user.role)
        new_refresh = _create_refresh_token(user.id)

        return {
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }

    # ------------------------------------------------------------------
    # Forgot password
    # ------------------------------------------------------------------
    @staticmethod
    async def forgot_password(db: AsyncSession, email: str) -> Dict[str, str]:
        """Generate a password-reset token and (asynchronously) send it via email.

        Always returns a success message to prevent email enumeration.
        """
        result = await db.execute(select(User).where(User.email == email))
        user: Optional[User] = result.scalars().first()

        if user is not None:
            reset_token = secrets.token_urlsafe(32)
            user.reset_token = reset_token
            user.reset_token_expires = datetime.now(timezone.utc) + timedelta(
                minutes=RESET_TOKEN_EXPIRE_MINUTES
            )
            await db.commit()

            # In production, dispatch an async email task here:
            # await send_password_reset_email(user.email, reset_token)

        return {"message": "If an account with that email exists, a reset link has been sent."}

    # ------------------------------------------------------------------
    # Reset password
    # ------------------------------------------------------------------
    @staticmethod
    async def reset_password(
        db: AsyncSession, token: str, new_password: str
    ) -> Dict[str, str]:
        """Validate the reset token and update the user's password."""
        result = await db.execute(
            select(User).where(
                User.reset_token == token,
                User.reset_token_expires >= datetime.now(timezone.utc),
            )
        )
        user: Optional[User] = result.scalars().first()

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token.",
            )

        user.password_hash = _hash_password(new_password)
        user.reset_token = None
        user.reset_token_expires = None
        await db.commit()

        return {"message": "Password has been reset successfully."}
