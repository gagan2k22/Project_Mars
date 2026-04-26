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
backend/app/utils/input_validation.py
Input validation and sanitization utilities
"""
from pydantic import BaseModel, validator, constr, Field
from typing import Optional
import re

class SearchRequest(BaseModel):
    """Validated search request with sanitization"""
    search: constr(max_length=100) = ""
    
    @validator('search')
    def sanitize_search(cls, v):
        """Remove special SQL characters to prevent injection"""
        if not v:
            return ""
        # Remove SQL special characters
        sanitized = re.sub(r'[%_\\;\'\"--]', '', v)
        return sanitized.strip()

class PaginationParams(BaseModel):
    """Validated pagination parameters"""
    page: int = Field(default=0, ge=0, description="Page number (0-indexed)")
    pageSize: int = Field(default=100, ge=1, le=50000, description="Items per page")
    
class BudgetSearchRequest(PaginationParams):
    """Budget tracker search with validation"""
    search: str = Field(default="", max_length=100)
    fy: str = Field(default="FY2024", pattern=r"^FY\d{4}$")
    
    @validator('search')
    def sanitize_search(cls, v):
        """Sanitize search input"""
        if not v:
            return ""
        # Remove SQL special characters
        sanitized = re.sub(r'[%_\\;\'\"--]', '', v)
        return sanitized.strip()

from app.utils.config import settings

class FileUploadValidator:
    """Validate file uploads"""
    
    @staticmethod
    def validate_excel_file(filename: str, file_size: int) -> tuple[bool, str]:
        # Check extension
        import os
        allowed = settings.ALLOWED_EXTENSIONS.split(',')
        ext = os.path.splitext(filename)[1].lower()
        if ext not in allowed:
            return False, f"Invalid file type. Allowed: {settings.ALLOWED_EXTENSIONS}"
        
        # Check size (convert MB to bytes)
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > 0 and file_size > max_bytes:
            return False, f"File too large. Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
        
        # Sanitize filename to prevent path traversal
        if '..' in filename or '/' in filename or '\\' in filename:
            return False, "Invalid filename"
        
        return True, ""

class StringSanitizer:
    """Utility class for string sanitization"""
    
    @staticmethod
    def sanitize_sql_input(value: str) -> str:
        """Remove SQL injection characters"""
        if not value:
            return ""
        # Remove dangerous SQL characters
        sanitized = re.sub(r'[;\'\"\\--]', '', value)
        return sanitized.strip()
    
    @staticmethod
    def sanitize_html(value: str) -> str:
        """Remove HTML/XSS characters"""
        if not value:
            return ""
        # Remove HTML tags and script content
        sanitized = re.sub(r'<[^>]*>', '', value)
        sanitized = re.sub(r'javascript:', '', sanitized, flags=re.IGNORECASE)
        return sanitized.strip()

