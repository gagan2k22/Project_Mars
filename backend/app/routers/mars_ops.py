from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.mars_logic import MarsLogicService
from app.utils.security import get_current_user
from typing import Optional

router = APIRouter(prefix="/mars", tags=["Mars Operations"])

@router.post("/run-allocation")
def run_fast_allocation(fy: str, db: Session = Depends(get_db)):
    """
    Execute Mars-powered vectorized allocation logic.
    """
    try:
        count = MarsLogicService.run_allocation_fast(db, fy)
        return {"status": "success", "records_created": count, "message": f"Successfully calculated allocations for {fy}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reconcile")
async def reconcile_budget(fy: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Reconcile system allocations against an external Excel file.
    """
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload an Excel file.")
    
    try:
        content = await file.read()
        result = MarsLogicService.reconcile_with_excel(db, fy, content)
        return result
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))
