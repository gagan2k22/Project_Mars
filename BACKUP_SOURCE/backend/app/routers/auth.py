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
Authentication endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt, JWTError
import bcrypt

from app.database import get_db
from app.models.schemas import User, RevokedToken
from app.utils.config import settings
from app.utils.validations import LoginRequest, LoginResponse
from app.utils.logger import logger
from app.middleware.rate_limiter import login_rate_limit
from app.utils.security import security, get_current_user
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter()

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

@router.post("/login")
async def login(
    request: LoginRequest, 
    db: Session = Depends(get_db),
    _rate_limit: bool = Depends(login_rate_limit)
):
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user:
        # Generic error - don't reveal if email exists
        logger.warning(f"Login attempt failed for: {request.email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not bcrypt.checkpw(request.password.encode('utf-8'), user.password_hash.encode('utf-8')):
        # Generic error - don't reveal which part failed
        logger.warning(f"Login attempt failed for: {request.email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Create token
    roles = [role.name for role in user.roles]
    access_token = create_access_token({"id": user.id, "email": user.email, "roles": roles})
    
    logger.info(f"User logged in: {user.email}")
    
    return {
        "token": access_token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "roles": roles,
            "isAdmin": "Admin" in roles or "ADMIN" in roles,
            "isSuperAdmin": "ADMIN" in roles
        }
    }

@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    🔐 GAP 7 FIX: Logout with Token Revocation
    Blacklists the current token until its natural expiry
    """
    token = credentials.credentials
    
    # Decode to get natural expiry (so we can clean up the DB later)
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        exp = datetime.utcfromtimestamp(payload.get("exp"))
    except Exception:
        # Fallback to 2 hours if decoding fails but somehow it passed get_current_user
        exp = datetime.utcnow() + timedelta(hours=2)
        
    revoked = RevokedToken(token=token, expires_at=exp)
    db.add(revoked)
    db.commit()
    
    logger.info(f"User logged out and token revoked: {current_user.email}")
    return {"status": "success", "message": "Successfully logged out"}
