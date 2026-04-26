"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
backend/app/routers/auth.py
Authentication endpoints — production-hardened
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import bcrypt
import secrets

from app.database import get_db
from app.models.schemas import User, RevokedToken, PasswordResetToken, ActivityLog
from app.utils.config import settings
from app.utils.validations import (
    LoginRequest, LoginResponse,
    PasswordResetRequest, PasswordResetVerify, PasswordResetSubmit,
)
from app.utils.logger import logger
from app.middleware.rate_limiter import login_rate_limit, password_reset_rate_limit
from app.utils.security import security, get_current_user, validate_password_strength
from app.utils.email_service import send_password_reset_email
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter()

# ── Helpers ───────────────────────────────────────────────────────────────────

def _utcnow() -> datetime:
    """Return current UTC time (timezone-aware)."""
    return datetime.now(timezone.utc)


def _utcfrom_timestamp(ts: float) -> datetime:
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def create_access_token(data: dict) -> str:
    """Create a signed JWT access token using the canonical settings value."""
    to_encode = data.copy()
    expire = _utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": _utcnow()})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def _log_activity(db: Session, user_id: int, action: str, details: str) -> None:
    """Append a row to the activity log (best-effort; never raises)."""
    try:
        entry = ActivityLog(
            user_id=user_id,
            action=action,
            details=details,
            timestamp=_utcnow(),
        )
        db.add(entry)
        db.flush()
    except Exception as exc:
        logger.warning(f"Activity log failed: {exc}")


def _revoke_all_user_tokens(db: Session, user_id: int, reason: str = "password_changed") -> None:
    """
    Insert a sentinel row that marks ALL tokens for this user as revoked.
    Any token with iat <= revoked_at is considered invalid.

    We store a special sentinel token value '<user:{id}>' so get_current_user
    can look up the revocation time and compare it against the token's iat.
    """
    sentinel = f"<user:{user_id}:revoked:{reason}:{secrets.token_hex(8)}>"
    expires_at = _utcnow() + timedelta(days=30)  # keep sentinel for 30 days
    revoked = RevokedToken(
        token=sentinel,
        user_id=user_id,
        revoked_at=_utcnow(),
        expires_at=expires_at,
        reason=reason,
    )
    db.add(revoked)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/login")
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
    _rate_limit: bool = Depends(login_rate_limit),
):
    """Authenticate user and return JWT access token."""
    user = db.query(User).filter(
        User.email == request.email,
        User.deleted_at == None,
    ).first()

    # Use constant-time comparison to prevent timing attacks
    _dummy_hash = "$2b$12$KIX/B7kJFJXDDXNWE1eUAOC5LlWrF7.nOH/fFPMvv8yBDY4J/9w5O"
    if not user:
        bcrypt.checkpw(request.password.encode("utf-8"), _dummy_hash.encode("utf-8"))
        logger.warning(f"Login failed — unknown email: {request.email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Verify password (handles bytes/str hash automatically)
    stored_hash = user.password_hash
    if isinstance(stored_hash, str):
        stored_hash = stored_hash.encode("utf-8")

    if not bcrypt.checkpw(request.password.encode("utf-8"), stored_hash):
        logger.warning(f"Login failed — wrong password: {user.email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive. Contact your administrator.")

    roles = [role.name for role in user.roles]
    access_token = create_access_token({"id": user.id, "email": user.email, "roles": roles})

    _log_activity(db, user.id, "login", f"Successful login from IP (tracked by rate-limiter)")
    db.commit()

    logger.info(f"User logged in: {user.email}")

    return {
        "token": access_token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "roles": roles,
            "isAdmin": "ADMIN" in roles,
            "isSuperAdmin": "ADMIN" in roles,
        },
    }


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Revoke current JWT token (blacklist until natural expiry)."""
    token = credentials.credentials

    # Determine natural expiry from the token payload
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"verify_exp": False},  # already validated by get_current_user
        )
        exp = _utcfrom_timestamp(payload["exp"])
    except Exception:
        exp = _utcnow() + timedelta(hours=8)

    revoked = RevokedToken(
        token=token,
        user_id=current_user.id,
        revoked_at=_utcnow(),
        expires_at=exp,
        reason="logout",
    )
    db.add(revoked)
    _log_activity(db, current_user.id, "logout", "User logged out")
    db.commit()

    logger.info(f"Token revoked on logout: {current_user.email}")
    return {"status": "success", "message": "Successfully logged out"}


@router.post("/request-password-reset")
async def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db),
    _rate_limit: bool = Depends(password_reset_rate_limit),
):
    """
    Request a password reset link.
    Always returns a generic success to prevent email enumeration.
    """
    user = db.query(User).filter(
        User.email == request.email,
        User.is_active == True,
        User.deleted_at == None,
    ).first()

    _GENERIC_RESPONSE = {
        "status": "success",
        "message": "If the email exists, a password reset link has been sent.",
    }

    if not user:
        logger.info(f"Password reset requested for unknown email: {request.email}")
        return _GENERIC_RESPONSE

    # Atomically invalidate existing tokens then create a new one
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used == False,
    ).update({"used": True}, synchronize_session=False)

    reset_token = secrets.token_urlsafe(48)
    expires_at = _utcnow() + timedelta(hours=1)

    token_obj = PasswordResetToken(
        user_id=user.id,
        token=reset_token,
        expires_at=expires_at,
        used=False,
    )
    db.add(token_obj)
    _log_activity(db, user.id, "password_reset_requested", "Password reset email sent")
    db.commit()

    # Send email (non-fatal if it fails — token is saved, user can retry)
    try:
        send_password_reset_email(user.email, reset_token)
    except Exception as exc:
        logger.error(f"Failed to send password reset email to {user.email}: {exc}")

    logger.info(f"Password reset token issued for: {user.email}")
    return _GENERIC_RESPONSE


@router.post("/verify-reset-token")
async def verify_reset_token(
    request: PasswordResetVerify,
    db: Session = Depends(get_db),
):
    """Check whether a password reset token is valid (not used, not expired)."""
    token_obj = db.query(PasswordResetToken).filter(
        PasswordResetToken.token == request.token,
        PasswordResetToken.used == False,
        PasswordResetToken.expires_at > _utcnow(),
    ).first()

    if not token_obj:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    return {"status": "valid", "message": "Token is valid"}


@router.post("/reset-password")
async def reset_password(
    request: PasswordResetSubmit,
    db: Session = Depends(get_db),
):
    """Reset user's password and invalidate all active sessions."""
    # Use SELECT FOR UPDATE to prevent race condition with concurrent resets
    token_obj = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token == request.token,
            PasswordResetToken.used == False,
            PasswordResetToken.expires_at > _utcnow(),
        )
        .with_for_update()
        .first()
    )

    if not token_obj:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    # Validate new password strength
    is_valid, error_msg = validate_password_strength(request.new_password)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    user = db.query(User).filter(User.id == token_obj.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Hash and store new password
    hashed = bcrypt.hashpw(
        request.new_password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")

    user.password_hash = hashed
    token_obj.used = True

    # Revoke all outstanding JWT tokens so stale sessions cannot be reused
    _revoke_all_user_tokens(db, user.id, reason="password_reset")
    _log_activity(db, user.id, "password_reset", "Password successfully reset")
    db.commit()

    logger.info(f"Password reset complete for: {user.email}")
    return {"status": "success", "message": "Password has been reset successfully"}
