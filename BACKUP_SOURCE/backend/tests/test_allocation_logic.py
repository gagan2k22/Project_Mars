"""
backend/tests/test_allocation_logic.py
Unit Test for Net Budget Allocation Logic
"""
import sys
import os

# Add backend directory to sys.path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models.schemas import ServiceMaster, FYFinancials, BOARow, BOAValue, NetBudgetAllocation
from app.services.allocation_service import AllocationService
from datetime import datetime

def setup_test_data(db: Session, fy: str):
    # Clear existing test data
    db.query(NetBudgetAllocation).filter(NetBudgetAllocation.fy == fy).delete()
    db.query(FYFinancials).filter(FYFinancials.fy == fy).delete()
    # Corrected delete with join
    row_ids = db.query(BOARow.id).filter(BOARow.fy == fy).all()
    if row_ids:
        db.query(BOAValue).filter(BOAValue.row_id.in_([r[0] for r in row_ids])).delete(synchronize_session=False)
    db.query(BOARow).filter(BOARow.fy == fy).delete()
    db.query(ServiceMaster).filter(ServiceMaster.uid.like('TEST-%')).delete(synchronize_session=False)
    db.commit()

    # 1. CASE 1: DEDICATED
    s1 = ServiceMaster(
        uid="TEST-DED-001",
        vendor="TEST VENDOR",
        description="Dedicated Service",
        service_type="DEDICATED",
        po_entity="PHARMOVA_API",
        tower="IT",
        budget_head="Software"
    )
    db.add(s1)
    db.flush()
    db.add(FYFinancials(service_id=s1.id, fy=fy, budget=1000000.0, actuals=800000.0))

    # 2. CASE 2: SHARED + BASIS
    # Setup BOA
    boa = BOARow(service_name="Zoom", basis="TEST-BASIS-001", total_count=100, fy=fy)
    db.add(boa)
    db.flush()
    db.add(BOAValue(row_id=boa.id, entity="JPM_CORPORATE", value=40))
    db.add(BOAValue(row_id=boa.id, entity="APAC_INFRA", value=35))
    db.add(BOAValue(row_id=boa.id, entity="EMEA_INFRA", value=25))

    s2 = ServiceMaster(
        uid="TEST-SHR-BAS-002",
        vendor="ZOOM",
        description="Shared with Basis",
        service_type="SHARED",
        allocation_basis="TEST-BASIS-001",
        po_entity="CORE_IT", # Should be ignored
        tower="IT",
        budget_head="Communication"
    )
    db.add(s2)
    db.flush()
    db.add(FYFinancials(service_id=s2.id, fy=fy, budget=2000000.0, actuals=1500000.0))

    # 3. CASE 3: SHARED FALLBACK
    s3 = ServiceMaster(
        uid="TEST-SHR-FAL-003",
        vendor="AZURE",
        description="Shared Fallback",
        service_type="SHARED",
        allocation_basis=None,
        po_entity="CLOUD_DEPT",
        tower="INFRA",
        budget_head="Cloud"
    )
    db.add(s3)
    db.flush()
    db.add(FYFinancials(service_id=s3.id, fy=fy, budget=500000.0, actuals=450000.0))

    # 4. GUARDED STATE: DEDICATED + BASIS
    s4 = ServiceMaster(
        uid="TEST-GUA-004",
        vendor="ORACLE",
        description="Dedicated with Basis (Guarded)",
        service_type="DEDICATED",
        allocation_basis="TEST-BASIS-001", # Should be ignored
        po_entity="DB_TEAM",
        tower="INFRA",
        budget_head="Database"
    )
    db.add(s4)
    db.flush()
    db.add(FYFinancials(service_id=s4.id, fy=fy, budget=1200000.0, actuals=1200000.0))

    db.commit()
    print("[OK] Test data setup complete.")

def run_tests():
    db = SessionLocal()
    fy = "FY2026"
    
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    setup_test_data(db, fy)
    
    print("\n--- Testing Budget Allocation ---")
    AllocationService.run_allocation(db, fy, "BUDGET")
    
    # Verify records
    allocs = db.query(NetBudgetAllocation).filter(NetBudgetAllocation.fy == fy, NetBudgetAllocation.allocation_type == "BUDGET").all()
    
    # Check Case 1
    a1 = next(a for a in allocs if a.uid == "TEST-DED-001")
    assert a1.po_entity == "PHARMOVA_API"
    assert a1.target_column == "02_PHARMOVA_API"
    assert a1.allocated_amount == 1000000.0
    assert a1.allocation_rule == "Dedicated"
    print("[OK] Case 1 (Dedicated) Passed")

    # Check Case 2
    a2s = [a for a in allocs if a.uid == "TEST-SHR-BAS-002"]
    assert len(a2s) == 3
    sums = sum(a.allocated_amount for a in a2s)
    assert abs(sums - 2000000.0) < 0.01
    jpm = next(a for a in a2s if a.po_entity == "JPM_CORPORATE")
    assert jpm.allocated_amount == 800000.0 # 40% of 2M
    print("[OK] Case 2 (Shared + Basis) Passed")

    # Check Case 3
    a3 = next(a for a in allocs if a.uid == "TEST-SHR-FAL-003")
    assert a3.po_entity == "CLOUD_DEPT"
    assert a3.allocated_amount == 500000.0
    assert a3.allocation_rule == "Shared-Fallback"
    print("[OK] Case 3 (Shared Fallback) Passed")

    # Check Guarded State
    a4 = next(a for a in allocs if a.uid == "TEST-GUA-004")
    assert a4.po_entity == "DB_TEAM"
    assert a4.allocated_amount == 1200000.0
    assert a4.allocation_rule == "Dedicated"
    print("[OK] Guarded State (Dedicated + Basis) Passed")

    print("\n--- Testing Actual Allocation ---")
    AllocationService.run_allocation(db, fy, "ACTUAL")
    actual_allocs = db.query(NetBudgetAllocation).filter(NetBudgetAllocation.fy == fy, NetBudgetAllocation.allocation_type == "ACTUAL").all()
    
    a1_act = next(a for a in actual_allocs if a.uid == "TEST-DED-001")
    assert a1_act.allocated_amount == 800000.0
    print("[OK] Actual Allocation Passed")

    print("\nALL ALLOCATION LOGIC TESTS PASSED!")
    db.close()

if __name__ == "__main__":
    run_tests()
