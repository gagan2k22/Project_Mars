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
CRITICAL FIX: Centralized Approval Filter Logic

This module provides ONE canonical filter for pending approvals to ensure:
- Sidebar counter matches approval list
- Bell notifications match approval list
- No filter divergence
- Consistent behavior across all endpoints

ISSUE FIXED:
- Sidebar showed 4 pending approvals
- Approval page showed 0 (empty list)
- Root cause: Different filters used in different places
"""

from sqlalchemy.orm import Query, Session
from app.models.schemas import ActualApproval, ServiceMaster, User


def get_pending_approval_filter(
    db: Session,
    user: User = None,
    fy: str = None,
    include_soft_deleted: bool = False
) -> Query:
    """
    CANONICAL pending approval filter - USE THIS EVERYWHERE
    
    This is the SINGLE SOURCE OF TRUTH for pending approval queries.
    
    Args:
        db: Database session
        user: Current user (for role-based filtering if needed)
        fy: Fiscal year filter (None = all FYs)
        include_soft_deleted: Whether to include soft-deleted records
    
    Returns:
        SQLAlchemy query with all filters applied
    
    Usage:
        # Sidebar counter
        count = get_pending_approval_filter(db).count()
        
        # Approval list
        approvals = get_pending_approval_filter(db, fy="FY2025").all()
        
        # Notifications
        recent = get_pending_approval_filter(db).limit(5).all()
    """
    # Start with base query joining ServiceMaster for UID-based filtering
    query = db.query(ActualApproval).join(
        ServiceMaster,
        ActualApproval.service_id == ServiceMaster.id
    )
    
    # FILTER 1: Status = PENDING_APPROVAL (ALWAYS)
    query = query.filter(ActualApproval.status == "PENDING_APPROVAL")
    
    # FILTER 2: Soft delete (ALWAYS exclude unless explicitly requested)
    if not include_soft_deleted:
        query = query.filter(ActualApproval.deleted_at.is_(None))
        query = query.filter(ServiceMaster.deleted_at.is_(None))
    
    # FILTER 3: Fiscal Year (OPTIONAL - if not specified, return ALL)
    if fy:
        # Extract FY prefix from fy parameter (e.g., "FY2024" -> "FY24")
        # Support both formats: FY2024 and FY24
        if fy.startswith("FY20"):
            fy_prefix = fy.replace("FY20", "FY")  # FY2024 -> FY24
        else:
            fy_prefix = fy  # Already in FY24 format
        
        # Filter by UID prefix - THIS IS THE SOURCE OF TRUTH
        query = query.filter(ServiceMaster.uid.like(f"{fy_prefix}-%"))
    
    # FILTER 4: Role-based visibility (OPTIONAL - currently not used)
    # If in future you want to restrict approvals by role:
    # if user and not user.is_super_admin:
    #     query = query.filter(ActualApproval.approver_role == user.role)
    
    return query


def get_pending_approval_count(
    db: Session,
    user: User = None,
    fy: str = None
) -> int:
    """
    Get count of pending approvals using canonical filter
    
    Args:
        db: Database session
        user: Current user
        fy: Fiscal year filter (None = all FYs)
    
    Returns:
        Count of pending approvals
    """
    return get_pending_approval_filter(db, user, fy).count()


def get_pending_approvals_list(
    db: Session,
    user: User = None,
    fy: str = None,
    limit: int = None
) -> list:
    """
    Get list of pending approvals using canonical filter
    
    Args:
        db: Database session
        user: Current user
        fy: Fiscal year filter (None = all FYs)
        limit: Maximum number of results (None = all)
    
    Returns:
        List of ActualApproval objects
    """
    query = get_pending_approval_filter(db, user, fy)
    query = query.order_by(ActualApproval.requested_at.desc())
    
    if limit:
        query = query.limit(limit)
    
    return query.all()


def validate_filter_consistency(db: Session, fy: str = None) -> dict:
    """
    Validate that count and list queries return consistent results
    
    This is a diagnostic function to detect filter mismatches.
    
    Args:
        db: Database session
        fy: Fiscal year filter
    
    Returns:
        Dictionary with count, list_size, and is_consistent flag
    """
    count = get_pending_approval_count(db, fy=fy)
    approvals = get_pending_approvals_list(db, fy=fy)
    list_size = len(approvals)
    
    is_consistent = (count == list_size)
    
    result = {
        "count": count,
        "list_size": list_size,
        "is_consistent": is_consistent,
        "fy_filter": fy or "ALL"
    }
    
    if not is_consistent:
        # Log mismatch for debugging
        import logging
        logger = logging.getLogger("opex_manager")
        logger.error(
            f"❌ FILTER MISMATCH DETECTED: "
            f"count={count}, list_size={list_size}, fy={fy}"
        )
    
    return result
