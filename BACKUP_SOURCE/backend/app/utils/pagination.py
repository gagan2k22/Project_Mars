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
GAP 5 FIX: Dynamic Pagination Configuration

Provides role-based, configurable pagination limits to prevent
hard-coded page sizes and enable flexible data access.

Features:
- Role-based page size limits
- Configurable defaults
- Export bypass for bulk operations
- Performance optimization
"""

from typing import Optional
from fastapi import HTTPException


class PaginationConfig:
    """
    Centralized pagination configuration with role-based limits.
    
    Prevents hard-coded page sizes and enables flexible pagination
    based on user roles and operation types.
    """
    
    # Default page sizes by role
    DEFAULT_PAGE_SIZE = 100
    MAX_PAGE_SIZE_VIEWER = 500
    MAX_PAGE_SIZE_EDITOR = 1000
    MAX_PAGE_SIZE_ADMIN = 5000
    MAX_PAGE_SIZE_EXPORT = 50000  # For exports
    
    # Absolute maximum (safety limit)
    ABSOLUTE_MAX_PAGE_SIZE = 50000
    
    @classmethod
    def get_max_page_size(cls, user_roles: list = None, is_export: bool = False) -> int:
        """
        Get maximum allowed page size based on user role.
        
        Args:
            user_roles: List of user role names
            is_export: Whether this is an export operation
        
        Returns:
            Maximum allowed page size
        """
        if is_export:
            return cls.MAX_PAGE_SIZE_EXPORT
        
        if not user_roles:
            return cls.DEFAULT_PAGE_SIZE
        
        # Check roles in priority order
        role_names = [r if isinstance(r, str) else r.name for r in user_roles]
        
        if 'ADMIN' in role_names or 'Admin' in role_names:
            return cls.MAX_PAGE_SIZE_ADMIN
        elif 'Editor' in role_names:
            return cls.MAX_PAGE_SIZE_EDITOR
        elif 'Viewer' in role_names:
            return cls.MAX_PAGE_SIZE_VIEWER
        
        return cls.DEFAULT_PAGE_SIZE
    
    @classmethod
    def validate_page_size(
        cls, 
        page_size: int, 
        user_roles: list = None, 
        is_export: bool = False
    ) -> int:
        """
        Validate and adjust page size based on role limits.
        
        Args:
            page_size: Requested page size
            user_roles: List of user role names
            is_export: Whether this is an export operation
        
        Returns:
            Validated page size (adjusted if exceeds limit)
        
        Raises:
            HTTPException: If page size exceeds absolute maximum
        """
        if page_size <= 0:
            return cls.DEFAULT_PAGE_SIZE
        
        if page_size > cls.ABSOLUTE_MAX_PAGE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"Page size cannot exceed {cls.ABSOLUTE_MAX_PAGE_SIZE}"
            )
        
        max_allowed = cls.get_max_page_size(user_roles, is_export)
        
        if page_size > max_allowed:
            # Auto-adjust to maximum allowed
            return max_allowed
        
        return page_size
    
    @classmethod
    def get_pagination_params(
        cls,
        page: int = 0,
        page_size: Optional[int] = None,
        user_roles: list = None,
        is_export: bool = False
    ) -> dict:
        """
        Get validated pagination parameters.
        
        Args:
            page: Page number (0-indexed)
            page_size: Requested page size (None = use default)
            user_roles: List of user role names
            is_export: Whether this is an export operation
        
        Returns:
            Dictionary with validated pagination params
        """
        if page_size is None:
            page_size = cls.DEFAULT_PAGE_SIZE
        
        validated_page_size = cls.validate_page_size(page_size, user_roles, is_export)
        
        return {
            'page': max(0, page),
            'page_size': validated_page_size,
            'offset': max(0, page) * validated_page_size,
            'limit': validated_page_size
        }


def paginate_query(query, page: int = 0, page_size: int = 100):
    """
    Apply pagination to a SQLAlchemy query.
    
    Args:
        query: SQLAlchemy query object
        page: Page number (0-indexed)
        page_size: Number of items per page
    
    Returns:
        Paginated query
    """
    offset = page * page_size
    return query.offset(offset).limit(page_size)


def get_pagination_metadata(total_count: int, page: int, page_size: int) -> dict:
    """
    Generate pagination metadata for API responses.
    
    Args:
        total_count: Total number of items
        page: Current page (0-indexed)
        page_size: Items per page
    
    Returns:
        Pagination metadata dictionary
    """
    total_pages = (total_count + page_size - 1) // page_size if page_size > 0 else 0
    
    return {
        'page': page,
        'page_size': page_size,
        'total_count': total_count,
        'total_pages': total_pages,
        'has_next': page < total_pages - 1,
        'has_previous': page > 0
    }
