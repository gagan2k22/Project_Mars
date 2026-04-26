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
Notification utility functions for OPEX Manager
Handles notification creation, deduplication, and management
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.schemas import Notification, User
import logging
import asyncio
from app.utils.websocket_manager import manager

logger = logging.getLogger(__name__)


def create_notification(
    db: Session,
    user_id: int,
    type: str,
    title: str,
    message: str,
    severity: str = "INFO",
    reference_id: int = None,
    reference_type: str = None,
    expires_in_days: int = 30,
    should_commit: bool = True
) -> Notification:
    """
    Create a notification with automatic deduplication
    
    Args:
        db: Database session
        user_id: Recipient user ID
        type: Notification type (ACTUAL_REJECTED, ACTUAL_APPROVED, etc.)
        title: Notification title
        message: Notification message
        severity: INFO, WARNING, or CRITICAL
        reference_id: ID of related entity (e.g., approval_id)
        reference_type: Type of related entity (e.g., "actual_approval")
        expires_in_days: Days until notification expires
    
    Returns:
        Notification object
    """
    try:
        # Generate dedup key for preventing duplicates
        dedup_key = f"{type}_{reference_id}" if reference_id else None
        
        # Check for existing notification (deduplication)
        if dedup_key:
            existing = db.query(Notification).filter(
                Notification.user_id == user_id,
                Notification.dedup_key == dedup_key,
                Notification.is_dismissed == False
            ).first()
            
            if existing:
                # Update existing notification instead of creating duplicate
                logger.info(f"Updating existing notification {existing.id} for user {user_id}")
                existing.message = message
                existing.title = title
                existing.severity = severity
                existing.created_at = datetime.now()
                existing.is_read = False  # Mark as unread again
                existing.is_read = False  # Mark as unread again
                if should_commit:
                    db.commit()
                    db.refresh(existing)
                else:
                    db.flush()
                return existing
        
        # Create new notification
        notification = Notification(
            user_id=user_id,
            type=type,
            severity=severity,
            title=title,
            message=message,
            reference_id=reference_id,
            reference_type=reference_type,
            dedup_key=dedup_key,
            expires_at=datetime.now() + timedelta(days=expires_in_days) if expires_in_days else None
        )
        
        db.add(notification)
        if should_commit:
            db.commit()
            db.refresh(notification)
        else:
            db.flush()
        
        logger.info(f"Created notification {notification.id} for user {user_id}: {type}")
        
        # Trigger WS notification (async fire-and-forget)
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                msg = {
                    "type": "NOTIFICATION",
                    "data": {
                        "id": notification.id,
                        "title": title,
                        "message": message,
                        "severity": severity,
                        "created_at": datetime.now().isoformat()
                    }
                }
                loop.create_task(manager.send_personal_message(msg, user_id))
        except Exception as ws_err:
            logger.warning(f"Failed to trigger WS notification: {ws_err}")

        return notification
        
    except IntegrityError as e:
        # Handle race condition where duplicate was created simultaneously
        if should_commit:
            db.rollback()
        logger.warning(f"Duplicate notification detected, fetching existing: {e}")
        
        existing = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.dedup_key == dedup_key
        ).first()
        
        return existing if existing else None
    
    except Exception as e:
        # ⚠️ CRITICAL FIX: Only rollback if we own the transaction
        if should_commit:
            db.rollback()
        logger.error(f"Error creating notification: {e}")
        # Re-raise only if this is critical
        if should_commit:
            raise
        else:
            # Non-critical failure - parent transaction should continue
            logger.warning(f"Non-critical notification failure (parent transaction unaffected): {e}")
            return None


def create_rejection_notification(
    db: Session,
    user_id: int,
    approval_id: int,
    uid: str,
    rejected_by: str,
    rejection_remarks: str,
    should_commit: bool = True
) -> Notification:
    """
    Create a notification for actual rejection
    
    Args:
        db: Database session
        user_id: User who submitted the request
        approval_id: ID of the rejected approval
        uid: Service UID
        rejected_by: Name of admin who rejected
        rejection_remarks: Reason for rejection
    
    Returns:
        Notification object
    """
    title = f"Actual Update Rejected - {uid}"
    message = f"Your actual update request for {uid} was rejected by {rejected_by}.\n\nReason: {rejection_remarks}\n\nYou can submit a corrected request."
    
    return create_notification(
        db=db,
        user_id=user_id,
        type="ACTUAL_REJECTED",
        title=title,
        message=message,
        severity="WARNING",
        reference_id=approval_id,
        reference_type="actual_approval",
        expires_in_days=90,  # Keep rejection notifications longer
        should_commit=should_commit
    )


def create_approval_notification(
    db: Session,
    user_id: int,
    approval_id: int,
    uid: str,
    approved_by: str,
    approved_actual: float,
    should_commit: bool = True
) -> Notification:
    """
    Create a notification for actual approval
    
    Args:
        db: Database session
        user_id: User who submitted the request
        approval_id: ID of the approved approval
        uid: Service UID
        approved_by: Name of admin who approved
        approved_actual: Approved actual amount
    
    Returns:
        Notification object
    """
    title = f"Actual Update Approved - {uid}"
    message = f"Your actual update request for {uid} has been approved by {approved_by}.\n\nApproved Amount: ₹{approved_actual:,.2f}"
    
    return create_notification(
        db=db,
        user_id=user_id,
        type="ACTUAL_APPROVED",
        title=title,
        message=message,
        severity="INFO",
        reference_id=approval_id,
        reference_type="actual_approval",
        expires_in_days=30,
        should_commit=should_commit
    )


def mark_notification_read(db: Session, notification_id: int, user_id: int) -> bool:
    """
    Mark a notification as read
    
    Args:
        db: Database session
        notification_id: ID of notification to mark as read
        user_id: User ID (for security check)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        notification = db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id  # Security: ensure user owns notification
        ).first()
        
        if not notification:
            logger.warning(f"Notification {notification_id} not found for user {user_id}")
            return False
        
        notification.is_read = True
        db.commit()
        
        logger.info(f"Marked notification {notification_id} as read for user {user_id}")
        return True
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error marking notification as read: {e}")
        return False


def dismiss_notification(db: Session, notification_id: int, user_id: int) -> bool:
    """
    Dismiss a notification
    
    Args:
        db: Database session
        notification_id: ID of notification to dismiss
        user_id: User ID (for security check)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        notification = db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()
        
        if not notification:
            return False
        
        notification.is_dismissed = True
        notification.is_read = True  # Also mark as read
        db.commit()
        
        logger.info(f"Dismissed notification {notification_id} for user {user_id}")
        return True
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error dismissing notification: {e}")
        return False


def get_unread_count(db: Session, user_id: int) -> int:
    """
    Get count of unread notifications for a user
    
    Args:
        db: Database session
        user_id: User ID
    
    Returns:
        Count of unread notifications
    """
    try:
        count = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False,
            Notification.is_dismissed == False
        ).count()
        
        return count
        
    except Exception as e:
        logger.error(f"Error getting unread count: {e}")
        return 0


def cleanup_expired_notifications(db: Session) -> int:
    """
    Clean up expired notifications
    Should be run periodically (e.g., daily cron job)
    
    Args:
        db: Database session
    
    Returns:
        Number of notifications cleaned up
    """
    try:
        now = datetime.now()
        
        # Find expired notifications
        expired = db.query(Notification).filter(
            Notification.expires_at != None,
            Notification.expires_at < now
        ).all()
        
        count = len(expired)
        
        # Mark as dismissed instead of deleting (for audit trail)
        for notif in expired:
            notif.is_dismissed = True
        
        db.commit()
        
        logger.info(f"Cleaned up {count} expired notifications")
        return count
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error cleaning up expired notifications: {e}")
        return 0
