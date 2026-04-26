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
Soft Delete Helper Functions
backend/app/utils/soft_delete.py

Provides soft delete functionality to replace hard deletes
NO FUNCTIONALITY CHANGE - Records are marked as deleted, not removed
"""
from datetime import datetime
from sqlalchemy.orm import Session
from typing import Any

def soft_delete(db: Session, record: Any, deleted_by_user_id: int) -> None:
    """
    Soft delete a record by setting deleted_at and deleted_by
    
    Args:
        db: Database session
        record: The record to soft delete
        deleted_by_user_id: ID of the user performing the deletion
    
    Returns:
        None - modifies the record in place
    """
    if hasattr(record, 'deleted_at'):
        record.deleted_at = datetime.now()
    
    if hasattr(record, 'deleted_by'):
        record.deleted_by = deleted_by_user_id
    
    # For users, also deactivate
    if hasattr(record, 'is_active'):
        record.is_active = False


def get_active_query(db: Session, model: Any):
    """
    Get a query that filters out soft-deleted records
    
    Args:
        db: Database session
        model: SQLAlchemy model class
    
    Returns:
        Query object filtered for active (non-deleted) records
    """
    query = db.query(model)
    
    if hasattr(model, 'deleted_at'):
        query = query.filter(model.deleted_at == None)
    
    return query


def is_deleted(record: Any) -> bool:
    """
    Check if a record is soft-deleted
    
    Args:
        record: The record to check
    
    Returns:
        True if deleted, False otherwise
    """
    if hasattr(record, 'deleted_at'):
        return record.deleted_at is not None
    return False
