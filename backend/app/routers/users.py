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
backend/app/routers/users.py
User management endpoints — production-hardened
"""
import json
import secrets
from datetime import datetime, timezone, timedelta
from typing import List, Optional

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import ActivityLog, RevokedToken, Role, User, UserRole
from app.utils.config import settings
from app.utils.logger import logger
from app.utils.security import get_current_user, require_admin, validate_password_strength

router = APIRouter()

# ── Allowed role names (single source of truth) ───────────────────────────────
ALLOWED_ROLES = {"ADMIN", "USER", "VIEWER"}


# ── Pydantic models ───────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    roles: List[str] = Field(default=["VIEWER"])
    is_active: bool = Field(default=True)
    po_entities: Optional[List[str]] = Field(
        default=None,
        description="PO entity codes user can access. Use ['*'] for all entities.",
    )

    model_config = ConfigDict(str_strip_whitespace=True)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8)
    roles: Optional[List[str]] = None
    is_active: Optional[bool] = None
    po_entities: Optional[List[str]] = None

    model_config = ConfigDict(str_strip_whitespace=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_po_entities(raw: Optional[str]) -> Optional[List[str]]:
    """Safely parse JSON-encoded po_entities string. Returns None on failure."""
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else None
    except (json.JSONDecodeError, TypeError):
        return None


def _validate_roles(roles: List[str]) -> List[str]:
    """
    Normalise role names to uppercase and validate against the approved list.
    Raises HTTPException if any role is not permitted.
    """
    normalised = [r.strip().upper() for r in roles]
    bad = [r for r in normalised if r not in ALLOWED_ROLES]
    if bad:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role(s): {bad}. Allowed roles: {sorted(ALLOWED_ROLES)}",
        )
    return normalised


def _get_or_create_role(db: Session, name: str) -> Role:
    role = db.query(Role).filter(Role.name == name).first()
    if not role:
        role = Role(name=name)
        db.add(role)
        db.flush()
    return role


def _revoke_all_user_tokens(db: Session, user_id: int, reason: str) -> None:
    """Insert a sentinel revocation record to invalidate all outstanding tokens."""
    sentinel = f"<user:{user_id}:revoked:{reason}:{secrets.token_hex(8)}>"
    db.add(RevokedToken(
        token=sentinel,
        user_id=user_id,
        revoked_at=_utcnow(),
        expires_at=_utcnow() + timedelta(days=30),
        reason=reason,
    ))


def _log_activity(db: Session, actor_id: int, action: str, details: str) -> None:
    try:
        db.add(ActivityLog(
            user_id=actor_id,
            action=action,
            details=details,
            timestamp=_utcnow(),
        ))
    except Exception as exc:
        logger.warning(f"Activity log write failed: {exc}")


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "roles": [role.name for role in user.roles],
        "is_active": user.is_active,
        "po_entities": _parse_po_entities(user.po_entities),
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/users")
async def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    page: int = Query(default=1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(default=50, ge=1, le=500, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Filter by name or email"),
    active_only: bool = Query(default=False, description="Return only active users"),
):
    """Get all users with pagination and optional search (Admin only)."""
    query = db.query(User).filter(User.deleted_at == None)

    if active_only:
        query = query.filter(User.is_active == True)

    if search:
        like = f"%{search}%"
        query = query.filter(
            (User.name.ilike(like)) | (User.email.ilike(like))
        )

    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),  # ceiling division
        "items": [_serialize_user(u) for u in users],
    }


@router.post("/users")
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new user (Admin only)."""
    # Normalise and validate roles before doing anything else
    normalised_roles = _validate_roles(user_data.roles)

    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="A user with this email already exists")

    is_valid, error_msg = validate_password_strength(user_data.password)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    hashed = bcrypt.hashpw(
        user_data.password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=hashed,
        is_active=user_data.is_active,
        po_entities=json.dumps(user_data.po_entities) if user_data.po_entities is not None else None,
    )
    db.add(new_user)
    db.flush()

    for role_name in normalised_roles:
        new_user.roles.append(_get_or_create_role(db, role_name))

    _log_activity(db, current_user.id, "user_created", f"Created user {user_data.email}")
    db.commit()
    db.refresh(new_user)

    logger.info(f"User created: {new_user.email} by {current_user.email}")
    return _serialize_user(new_user)


@router.put("/users/{user_id}")
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update a user (Admin only). Revokes all active sessions on significant changes."""
    user = db.query(User).filter(User.id == user_id, User.deleted_at == None).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    needs_revocation = False

    if user_data.name is not None:
        user.name = user_data.name

    if user_data.email is not None:
        clash = db.query(User).filter(
            User.email == user_data.email,
            User.id != user_id,
        ).first()
        if clash:
            raise HTTPException(status_code=400, detail="Email already in use by another user")
        user.email = user_data.email
        needs_revocation = True

    if user_data.password:
        is_valid, error_msg = validate_password_strength(user_data.password)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        user.password_hash = bcrypt.hashpw(
            user_data.password.encode("utf-8"),
            bcrypt.gensalt(rounds=12),
        ).decode("utf-8")
        needs_revocation = True

    if user_data.is_active is not None:
        if not user_data.is_active and user.is_active:
            # Deactivating: revoke all tokens immediately
            needs_revocation = True
        user.is_active = user_data.is_active

    if user_data.po_entities is not None:
        user.po_entities = json.dumps(user_data.po_entities)

    if user_data.roles is not None:
        normalised_roles = _validate_roles(user_data.roles)
        user.roles.clear()
        for role_name in normalised_roles:
            user.roles.append(_get_or_create_role(db, role_name))
        needs_revocation = True

    if needs_revocation:
        _revoke_all_user_tokens(db, user.id, reason="account_modified")

    _log_activity(db, current_user.id, "user_updated", f"Updated user {user.email}")
    db.commit()
    db.refresh(user)

    logger.info(f"User updated: {user.email} by {current_user.email}")
    return _serialize_user(user)


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Soft-delete a user and revoke all their active sessions (Admin only)."""
    user = db.query(User).filter(User.id == user_id, User.deleted_at == None).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")

    # Guard: must not remove the last ADMIN
    if any(r.name == "ADMIN" for r in user.roles):
        admin_count = (
            db.query(User)
            .join(User.roles)
            .filter(Role.name == "ADMIN", User.deleted_at == None)
            .count()
        )
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Cannot delete the last admin user")

    email = user.email
    user.deleted_at = _utcnow()
    user.deleted_by = current_user.id
    user.is_active = False

    # Revoke all outstanding sessions immediately
    _revoke_all_user_tokens(db, user.id, reason="account_deleted")
    _log_activity(db, current_user.id, "user_deleted", f"Soft-deleted user {email}")
    db.commit()

    logger.info(f"User soft-deleted: {email} by {current_user.email}")
    return {"message": "User deleted successfully"}


@router.get("/users/me")
async def get_current_user_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the currently authenticated user's profile."""
    return _serialize_user(current_user)
