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

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload
from typing import List
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models.schemas import ImportLog, User
from app.utils.security import get_current_user
from app.utils.input_validation import FileUploadValidator
from app.utils.logger import logger

router = APIRouter()

class ImportLogResponse(BaseModel):
    id: int
    createdAt: datetime
    type: str
    filename: str
    user: dict | None
    totalRows: int
    acceptedRows: int
    rejectedRows: int
    status: str

    class Config:
        from_attributes = True

@router.get("/import-history")
async def get_import_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all import history logs with eager loading to prevent N+1 queries"""
    # Use joinedload to eager load user relationship
    logs = db.query(ImportLog).options(joinedload(ImportLog.user)).order_by(ImportLog.created_at.desc()).all()
    
    result = []
    for log in logs:
        # User info
        user_info = None
        if log.user:
            user_info = {"id": log.user.id, "name": log.user.name}
            
        result.append({
            "id": log.id,
            "createdAt": log.created_at,
            "type": log.type,
            "filename": log.filename,
            "user": user_info,
            "totalRows": log.total_rows,
            "acceptedRows": log.accepted_rows,
            "rejectedRows": log.rejected_rows,
            "status": log.status
        })
    
    return result

@router.post("/actuals/import")
async def import_actuals(
    file: UploadFile = File(...),
    dryRun: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Import actuals data from Excel file
    Supports dry run mode for preview before actual import
    """
    # Validate file
    is_valid, error_msg = FileUploadValidator.validate_excel_file(
        file.filename, 
        file.size if hasattr(file, 'size') else 0
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    try:
        content = await file.read()
        
        # Import pandas for Excel processing
        import pandas as pd
        import io
        
        # Read Excel file
        df = pd.read_excel(io.BytesIO(content))
        df = df.fillna("")
        
        # Prepare report
        accepted = []
        rejected = []
        
        # Expected columns: Invoice No, Invoice Date, Amount, UID (to match service)
        for index, row in df.iterrows():
            try:
                invoice_no = str(row.get('Invoice No', '')).strip()
                invoice_date = row.get('Invoice Date')
                amount = row.get('Amount', 0)
                uid = str(row.get('UID', '')).strip()
                
                errors = []
                
                # Validation
                if not invoice_no:
                    errors.append("Missing Invoice No")
                if not invoice_date:
                    errors.append("Missing Invoice Date")
                if not amount or amount == 0:
                    errors.append("Invalid Amount")
                if not uid:
                    errors.append("Missing UID")
                
                # Check if UID exists
                from app.models.schemas import ServiceMaster, FYFinancials
                service = db.query(ServiceMaster).filter(ServiceMaster.uid == uid).first()
                if not service:
                    errors.append(f"UID {uid} not found")
                
                if errors:
                    rejected.append({
                        "rowIndex": index + 2,  # Excel row number (1-indexed + header)
                        "invoiceNo": invoice_no,
                        "invoiceDate": str(invoice_date),
                        "amount": amount,
                        "errors": errors
                    })
                else:
                    accepted.append({
                        "rowIndex": index + 2,
                        "invoiceNo": invoice_no,
                        "invoiceDate": invoice_date,
                        "amount": float(amount),
                        "uid": uid
                    })
                    
            except Exception as e:
                logger.error(f"Row {index} processing error: {e}")
                rejected.append({
                    "rowIndex": index + 2,
                    "invoiceNo": str(row.get('Invoice No', '')),
                    "invoiceDate": str(row.get('Invoice Date', '')),
                    "amount": str(row.get('Amount', '')),
                    "errors": [str(e)]
                })
        
        # If not dry run, actually import the data
        if not dryRun and len(accepted) > 0:
            from app.models.schemas import ServiceMaster, FYFinancials
            from app.utils.config import settings
            
            for item in accepted:
                service = db.query(ServiceMaster).filter(ServiceMaster.uid == item['uid']).first()
                if service:
                    # Update actuals for the current FY
                    financial = db.query(FYFinancials).filter_by(
                        service_id=service.id, 
                        fy=settings.DEFAULT_FY
                    ).first()
                    
                    if not financial:
                        financial = FYFinancials(
                            service_id=service.id,
                            fy=settings.DEFAULT_FY,
                            budget=0.0,
                            actuals=0.0
                        )
                        db.add(financial)
                    
                    # Add to existing actuals
                    financial.actuals += item['amount']
            
            # Create import log
            import_log = ImportLog(
                type="ACTUALS",
                filename=file.filename,
                user_id=current_user.id,
                total_rows=len(df),
                accepted_rows=len(accepted),
                rejected_rows=len(rejected),
                status="Completed" if len(rejected) == 0 else "Partial",
                error_details=f"Accepted: {len(accepted)}, Rejected: {len(rejected)}"
            )
            db.add(import_log)
            db.commit()
        
        return {
            "status": "success" if not dryRun else "preview",
            "report": {
                "accepted": accepted,
                "rejected": rejected,
                "total": len(df)
            }
        }
        
    except Exception as e:
        logger.error(f"Actuals import failed: {e}")
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")
