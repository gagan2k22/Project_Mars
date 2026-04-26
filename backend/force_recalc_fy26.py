"""
Script to trigger recalculation for FY2026
"""
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from app.database import SessionLocal
from app.services.allocation_service import AllocationService
from app.utils.constants import AllocationType

def run_recalc():
    db = SessionLocal()
    try:
        fy = "FY2026"
        print(f"Triggering recalculation for {fy}...")
        
        # Recalculate PO_ENTITY (01)
        res1 = AllocationService.run_allocation(db, fy, AllocationType.PO_ENTITY, force=True)
        print(f"PO_ENTITY (01) records created: {res1}")
        
        # Recalculate BUDGET (02)
        res2 = AllocationService.run_allocation(db, fy, AllocationType.BUDGET, force=True)
        print(f"BUDGET (02) records created: {res2}")
        
        db.commit()
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    run_recalc()
