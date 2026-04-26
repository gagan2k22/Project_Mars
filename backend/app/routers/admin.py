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
Admin management router for OPEX Manager
Handles fiscal year archiving, locking, and emergency unlocking
"""

from fastapi import APIRouter, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.database import get_db
from app.models.schemas import FYArchive, User, ActivityLog
from app.utils.security import super_admin_required

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

@router.post("/archive-fy/{fy}")
async def archive_fiscal_year(
    fy: str,
    remarks: str = Form(...),
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """
    Archive and lock a fiscal year.
    Once locked, no actual or budget updates are allowed even by admins.
    """
    logger.info(f"🔒 Archiving FY {fy} requested by admin: {admin.email}")
    
    # Check if already archived
    existing = db.query(FYArchive).filter(FYArchive.fy == fy).first()
    if existing:
        if existing.is_locked:
            raise HTTPException(status_code=400, detail=f"FY {fy} is already archived and locked")
        else:
            # Re-lock if it was unlocked
            existing.is_locked = True
            existing.remarks = remarks
            existing.archived_at = datetime.now()
            existing.archived_by = admin.id
            existing.unlocked_at = None
            existing.unlocked_by = None
            existing.unlock_reason = None
    else:
        # Create new archive entry
        archive = FYArchive(
            fy=fy,
            archived_by=admin.id,
            is_locked=True,
            remarks=remarks
        )
        db.add(archive)
    
    # Activity log
    activity = ActivityLog(
        user_id=admin.id,
        action="ARCHIVE_FY",
        details=f"Archived and locked Fiscal Year {fy}. Remarks: {remarks}"
    )
    db.add(activity)
    
    db.commit()
    
    return {
        "status": "success",
        "message": f"Fiscal Year {fy} has been archived and locked",
        "fy": fy,
        "archived_by": admin.name or admin.email
    }

@router.post("/unlock-fy/{fy}")
async def unlock_fiscal_year(
    fy: str,
    unlock_reason: str = Form(...),
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """
    Emergency unlock of an archived fiscal year.
    Requires super admin privilege and a valid reason.
    """
    logger.warning(f"🔓 EMERGENCY UNLOCK for FY {fy} requested by admin: {admin.email}")
    
    if not unlock_reason or len(unlock_reason.strip()) < 10:
        raise HTTPException(status_code=400, detail="A detailed unlock reason (min 10 chars) is required for audit purposes")
    
    archive = db.query(FYArchive).filter(FYArchive.fy == fy).first()
    if not archive:
        raise HTTPException(status_code=404, detail=f"FY {fy} not found in archives")
    
    if not archive.is_locked:
        return {"status": "success", "message": f"FY {fy} is already unlocked"}
    
    # Update archive entry
    archive.is_locked = False
    archive.unlocked_at = datetime.now()
    archive.unlocked_by = admin.id
    archive.unlock_reason = unlock_reason
    
    # Activity log
    activity = ActivityLog(
        user_id=admin.id,
        action="UNLOCK_FY",
        details=f"EMERGENCY UNLOCK of Fiscal Year {fy}. Reason: {unlock_reason}"
    )
    db.add(activity)
    
    db.commit()
    
    return {
        "status": "success",
        "message": f"Fiscal Year {fy} has been temporarily unlocked",
        "fy": fy,
        "unlocked_by": admin.name or admin.email
    }

@router.get("/archives")
async def get_all_archives(
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_required)
):
    """
    Get list of all archived fiscal years
    """
    archives = db.query(FYArchive).order_by(FYArchive.fy.desc()).all()
    return [
        {
            "fy": a.fy,
            "is_locked": a.is_locked,
            "archived_at": a.archived_at.isoformat() if a.archived_at else None,
            "archived_by": a.archived_by_user.name if a.archived_by_user else "System",
            "remarks": a.remarks,
            "unlocked_at": a.unlocked_at.isoformat() if a.unlocked_at else None,
            "unlocked_by": a.unlocked_by_user.name if a.unlocked_by_user else None,
            "unlock_reason": a.unlock_reason
        }
        for a in archives
    ]
