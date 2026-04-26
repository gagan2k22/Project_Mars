"""
Test script to verify Net Budget allocation logic implementation
"""
from app.database import SessionLocal
from app.models.schemas import ServiceMaster, FYFinancials, NetBudgetAllocation, BOARow
from app.services.allocation_service import AllocationService
from sqlalchemy import func

db = SessionLocal()

try:
    print("=" * 80)
    print("NET BUDGET ALLOCATION VERIFICATION TEST")
    print("=" * 80)
    
    # Test FY
    fy = "FY2024"
    
    # 1. Sample Services Check
    print(f"\n1. SAMPLE SERVICES FOR {fy}")
    print("-" * 80)
    services = db.query(ServiceMaster).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None
    ).limit(5).all()
    
    for s in services:
        fin = next((f for f in s.financials if f.fy == fy), None)
        print(f"UID: {s.uid}")
        print(f"  Service Type: {s.service_type}")
        print(f"  PO Entity: {s.po_entity}")
        print(f"  Allocation Basis: {s.allocation_basis}")
        print(f"  Budget: {fin.budget if fin else 0}")
        print()
    
    # 2. BOA Basis Check
    print(f"\n2. ALLOCATION BASIS (BOA) FOR {fy}")
    print("-" * 80)
    boa_rows = db.query(BOARow).filter(BOARow.fy == fy).limit(3).all()
    for boa in boa_rows:
        print(f"Basis: {boa.basis}")
        print(f"  Total Count: {boa.total_count}")
        for val in boa.values:
            print(f"    {val.entity}: {val.value} ({val.value/boa.total_count*100:.2f}%)")
        print()
    
    # 3. Run Allocation
    print(f"\n3. RUNNING ALLOCATION FOR {fy}")
    print("-" * 80)
    count = AllocationService.run_allocation(db, fy, "BUDGET", force=True)
    print(f"✅ Created {count} allocation records")
    
    # 4. Verify Allocations
    print(f"\n4. ALLOCATION VERIFICATION")
    print("-" * 80)
    
    # Sample allocated records
    allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).limit(10).all()
    
    for alloc in allocations:
        print(f"UID: {alloc.uid}")
        print(f"  Rule: {alloc.allocation_rule}")
        print(f"  Target Column: {alloc.target_column}")
        print(f"  Amount: {alloc.allocated_amount}")
        print(f"  Percentage: {alloc.allocation_pct}%")
        print(f"  Reason: {alloc.allocation_reason}")
        print()
    
    # 5. Column Distribution
    print(f"\n5. COLUMN DISTRIBUTION (02_* columns)")
    print("-" * 80)
    column_stats = db.query(
        NetBudgetAllocation.target_column,
        func.count(NetBudgetAllocation.id).label('count'),
        func.sum(NetBudgetAllocation.allocated_amount).label('total')
    ).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).group_by(NetBudgetAllocation.target_column).all()
    
    for col, cnt, total in column_stats[:15]:
        print(f"{col}: {cnt} records, Total: ₹{total:,.0f}")
    
    # 6. Validation Summary
    print(f"\n6. VALIDATION SUMMARY")
    print("-" * 80)
    
    # Check if all amounts are in 02_* columns
    non_02_cols = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET",
        ~NetBudgetAllocation.target_column.like("02_%")
    ).count()
    
    print(f"✅ All allocations in 02_* columns: {non_02_cols == 0}")
    print(f"   Non-02 columns found: {non_02_cols}")
    
    # Check sum validation
    alloc_sums = db.query(
        NetBudgetAllocation.uid,
        func.sum(NetBudgetAllocation.allocated_amount).label("total_alloc")
    ).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).group_by(NetBudgetAllocation.uid).all()
    
    budget_sums = db.query(
        ServiceMaster.uid,
        FYFinancials.budget
    ).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None
    ).all()
    
    budget_map = {r[0]: r[1] for r in budget_sums}
    
    mismatches = 0
    for row in alloc_sums:
        expected = budget_map.get(row.uid, 0.0)
        if abs(row.total_alloc - expected) > 0.05:
            mismatches += 1
            if mismatches <= 3:
                print(f"   ⚠️ Mismatch: {row.uid} - Expected: {expected}, Got: {row.total_alloc}")
    
    print(f"✅ Sum validation passed: {mismatches == 0}")
    print(f"   Mismatches found: {mismatches}")
    
    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)
    
finally:
    db.close()
