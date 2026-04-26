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
backend/app/utils/security.py
Security utilities and configurations
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import secrets
import string

from app.database import get_db
from app.models.schemas import User, RevokedToken
from app.utils.config import settings
from app.utils.logger import logger

# Security scheme
security = HTTPBearer()

class SecurityConfig:
    """Security configuration constants"""
    
    # JWT Settings
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 120  # 2 hours (reduced from 24)
    JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
    
    # Password Requirements
    MIN_PASSWORD_LENGTH = 8
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGIT = True
    REQUIRE_SPECIAL_CHAR = True
    
    # Rate Limiting
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_WINDOW_MINUTES = 15
    API_MAX_REQUESTS = 100
    API_WINDOW_MINUTES = 1
    
    # File Upload
    MAX_FILE_SIZE_MB = 10
    ALLOWED_EXTENSIONS = {'.xlsx', '.xls', '.csv'}

def generate_strong_password(length: int = 16) -> str:
    """
    Generate a cryptographically strong random password
    
    Args:
        length: Password length (minimum 12)
        
    Returns:
        Strong random password
    """
    if length < 12:
        length = 12
    
    alphabet = string.ascii_letters + string.digits + string.punctuation
    
    # Ensure at least one of each required character type
    password = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(string.punctuation),
    ]
    
    # Fill the rest randomly
    password += [secrets.choice(alphabet) for _ in range(length - 4)]
    
    # Shuffle to avoid predictable pattern
    secrets.SystemRandom().shuffle(password)
    
    return ''.join(password)

def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password meets security requirements
    
    Returns:
        (is_valid, error_message)
    """
    if len(password) < SecurityConfig.MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {SecurityConfig.MIN_PASSWORD_LENGTH} characters"
    
    if SecurityConfig.REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    
    if SecurityConfig.REQUIRE_LOWERCASE and not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    
    if SecurityConfig.REQUIRE_DIGIT and not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"
    
    if SecurityConfig.REQUIRE_SPECIAL_CHAR and not any(c in string.punctuation for c in password):
        return False, "Password must contain at least one special character"
    
    return True, ""

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token
    
    Args:
        data: Data to encode in token
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=SecurityConfig.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET, 
        algorithm=SecurityConfig.JWT_ALGORITHM
    )
    
    return encoded_jwt

def verify_token(token: str) -> dict:
    """
    Verify and decode JWT token
    
    Args:
        token: JWT token to verify
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[SecurityConfig.JWT_ALGORITHM]
        )
        return payload
    except JWTError as e:
        logger.warning(f"Token verification failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

def decode_access_token(token: str) -> Optional[dict]:
    """
    Safely decode JWT token without throwing HTTPException.
    Returns None if token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[SecurityConfig.JWT_ALGORITHM]
        )
        return payload
    except Exception as e:
        logger.debug(f"Token decode failed: {str(e)}")
        return None

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token
    
    Args:
        credentials: HTTP Bearer credentials
        db: Database session
        
    Returns:
        Current user object
        
    Raises:
        HTTPException: If authentication fails
    """
    token = credentials.credentials

    # Check individual token revocation
    is_revoked = db.query(RevokedToken).filter(RevokedToken.token == token).first()
    if is_revoked:
        logger.warning(f"Revoked token used: {token[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or logged out",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(token)

    # Check user-level sentinel revocations (issued on password change / deactivation).
    # A sentinel row with this user_id whose revoked_at is AFTER the token's iat
    # means the token was issued before the account was modified → reject it.
    token_iat = payload.get("iat")
    user_id_in_token = payload.get("id")
    if token_iat and user_id_in_token:
        from datetime import datetime, timezone
        iat_dt = datetime.fromtimestamp(token_iat, tz=timezone.utc)
        sentinel = (
            db.query(RevokedToken)
            .filter(
                RevokedToken.user_id == user_id_in_token,
                RevokedToken.token.like(f"<user:{user_id_in_token}:revoked:%"),
                RevokedToken.revoked_at > iat_dt,
            )
            .first()
        )
        if sentinel:
            logger.warning(
                f"Token pre-dates account modification for user {user_id_in_token}: "
                f"iat={iat_dt}, revoked_at={sentinel.revoked_at}"
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session invalidated due to account changes. Please log in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    user_id = payload.get("id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    return user

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Require user to have ADMIN role
    
    BUSINESS RULE: ADMIN is the single administrative role with all permissions.
    There is no separate "Global Admin" - ADMIN has both general and super admin capabilities.
    """
    roles = [role.name for role in current_user.roles]
    if "ADMIN" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

async def super_admin_required(current_user: User = Depends(get_current_user)) -> User:
    """
    Require user to have ADMIN role
    
    BUSINESS RULE: ADMIN is the single administrative role with all permissions.
    This function is an alias for require_admin for backward compatibility.
    Both require_admin and super_admin_required check for the same ADMIN role.
    """
    roles = [role.name for role in current_user.roles]
    if "ADMIN" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal attacks
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import os
    import re
    
    # Get just the filename, no path
    filename = os.path.basename(filename)
    
    # Remove any non-alphanumeric characters except dots, dashes, underscores
    filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
    
    # Prevent hidden files
    if filename.startswith('.'):
        filename = '_' + filename[1:]
    
    return filename

class CSRFProtection:
    """
    Simple CSRF token generation and validation
    For production, use a proper CSRF library
    """
    
    @staticmethod
    def generate_token() -> str:
        """Generate CSRF token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate_token(token: str, expected: str) -> bool:
        """Validate CSRF token using constant-time comparison"""
        return secrets.compare_digest(token, expected)
