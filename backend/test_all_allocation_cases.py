"""
Comprehensive test for all 3 allocation cases with detailed verification
"""
from app.database import SessionLocal
from app.models.schemas import ServiceMaster, FYFinancials, NetBudgetAllocation, BOARow
from app.services.allocation_service import AllocationService
from sqlalchemy import func

db = SessionLocal()

try:
    print("=" * 100)
    print("COMPREHENSIVE NET BUDGET ALLOCATION TEST - ALL 3 CASES")
    print("=" * 100)
    
    fy = "FY2024"
    
    # Run allocation first
    print(f"\n🔄 Running allocation for {fy}...")
    count = AllocationService.run_allocation(db, fy, "BUDGET", force=True)
    print(f"✅ Created {count} allocation records\n")
    
    # CASE 1: DEDICATED SERVICES
    print("\n" + "=" * 100)
    print("CASE 1: DEDICATED SERVICES (100% to UID PO Entity)")
    print("=" * 100)
    
    dedicated_services = db.query(ServiceMaster).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None,
        ServiceMaster.service_type == "Dedicated"
    ).limit(5).all()
    
    for s in dedicated_services:
        fin = next((f for f in s.financials if f.fy == fy), None)
        if not fin or fin.budget == 0:
            continue
            
        print(f"\n📌 UID: {s.uid}")
        print(f"   Service Type: {s.service_type}")
        print(f"   PO Entity: {s.po_entity}")
        print(f"   Allocation Basis: {s.allocation_basis or 'None'}")
        print(f"   Budget: ₹{fin.budget:,.0f}")
        
        # Get allocations
        allocs = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.uid == s.uid,
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET"
        ).all()
        
        print(f"   Allocations:")
        total_allocated = 0
        for a in allocs:
            print(f"      → {a.target_column}: ₹{a.allocated_amount:,.0f} ({a.allocation_pct}%)")
            print(f"         Rule: {a.allocation_rule}")
            print(f"         Reason: {a.allocation_reason}")
            total_allocated += a.allocated_amount
        
        # Validation
        if abs(total_allocated - fin.budget) < 0.01:
            print(f"   ✅ PASS: Total allocated (₹{total_allocated:,.0f}) = Budget (₹{fin.budget:,.0f})")
        else:
            print(f"   ❌ FAIL: Total allocated (₹{total_allocated:,.0f}) ≠ Budget (₹{fin.budget:,.0f})")
    
    # CASE 2: SHARED + BASIS
    print("\n" + "=" * 100)
    print("CASE 2: SHARED SERVICES WITH ALLOCATION BASIS (Split across multiple entities)")
    print("=" * 100)
    
    # Find services with basis
    shared_with_basis = db.query(ServiceMaster).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None,
        ServiceMaster.service_type == "Shared",
        ServiceMaster.allocation_basis != None
    ).limit(5).all()
    
    for s in shared_with_basis:
        fin = next((f for f in s.financials if f.fy == fy), None)
        if not fin or fin.budget == 0:
            continue
        
        # Check if basis exists in BOA
        boa = db.query(BOARow).filter(
            BOARow.fy == fy,
            BOARow.basis == s.allocation_basis
        ).first()
        
        if not boa:
            continue
            
        print(f"\n📌 UID: {s.uid}")
        print(f"   Service Type: {s.service_type}")
        print(f"   PO Entity (Informational): {s.po_entity}")
        print(f"   Allocation Basis: {s.allocation_basis}")
        print(f"   Budget: ₹{fin.budget:,.0f}")
        
        # Show BOA breakdown
        print(f"   BOA Breakdown:")
        for val in boa.values:
            pct = (val.value / boa.total_count) * 100
            print(f"      {val.entity}: {val.value}/{boa.total_count} ({pct:.2f}%)")
        
        # Get allocations
        allocs = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.uid == s.uid,
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET"
        ).all()
        
        print(f"   Allocations:")
        total_allocated = 0
        for a in allocs:
            print(f"      → {a.target_column}: ₹{a.allocated_amount:,.0f} ({a.allocation_pct:.2f}%)")
            print(f"         Rule: {a.allocation_rule}")
            total_allocated += a.allocated_amount
        
        # Validation
        if abs(total_allocated - fin.budget) < 0.01:
            print(f"   ✅ PASS: Total allocated (₹{total_allocated:,.0f}) = Budget (₹{fin.budget:,.0f})")
        else:
            print(f"   ❌ FAIL: Total allocated (₹{total_allocated:,.0f}) ≠ Budget (₹{fin.budget:,.0f})")
        
        if len(allocs) > 1:
            print(f"   ✅ PASS: Multiple entities allocated ({len(allocs)} entities)")
        else:
            print(f"   ⚠️  WARNING: Only {len(allocs)} entity allocated (expected multiple)")
    
    # CASE 3: SHARED FALLBACK
    print("\n" + "=" * 100)
    print("CASE 3: SHARED SERVICES WITHOUT BASIS (Fallback to UID PO Entity)")
    print("=" * 100)
    
    shared_no_basis = db.query(ServiceMaster).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None,
        ServiceMaster.service_type == "Shared",
        ServiceMaster.allocation_basis == None
    ).limit(5).all()
    
    for s in shared_no_basis:
        fin = next((f for f in s.financials if f.fy == fy), None)
        if not fin or fin.budget == 0:
            continue
            
        print(f"\n📌 UID: {s.uid}")
        print(f"   Service Type: {s.service_type}")
        print(f"   PO Entity: {s.po_entity}")
        print(f"   Allocation Basis: None (Fallback mode)")
        print(f"   Budget: ₹{fin.budget:,.0f}")
        
        # Get allocations
        allocs = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.uid == s.uid,
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET"
        ).all()
        
        print(f"   Allocations:")
        total_allocated = 0
        for a in allocs:
            print(f"      → {a.target_column}: ₹{a.allocated_amount:,.0f} ({a.allocation_pct}%)")
            print(f"         Rule: {a.allocation_rule}")
            print(f"         Reason: {a.allocation_reason}")
            total_allocated += a.allocated_amount
        
        # Validation
        if abs(total_allocated - fin.budget) < 0.01:
            print(f"   ✅ PASS: Total allocated (₹{total_allocated:,.0f}) = Budget (₹{fin.budget:,.0f})")
        else:
            print(f"   ❌ FAIL: Total allocated (₹{total_allocated:,.0f}) ≠ Budget (₹{fin.budget:,.0f})")
        
        if len(allocs) == 1:
            print(f"   ✅ PASS: Single entity allocation (fallback mode)")
        else:
            print(f"   ⚠️  WARNING: {len(allocs)} entities allocated (expected 1 in fallback)")
    
    # FINAL SUMMARY
    print("\n" + "=" * 100)
    print("FINAL VALIDATION SUMMARY")
    print("=" * 100)
    
    # 1. All in 02_* columns
    non_02 = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET",
        ~NetBudgetAllocation.target_column.like("02_%")
    ).count()
    
    print(f"\n1. Column Naming Convention:")
    print(f"   ✅ All allocations in 02_* columns: {non_02 == 0}")
    if non_02 > 0:
        print(f"   ❌ Found {non_02} allocations in non-02 columns")
    
    # 2. Sum validation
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
    
    print(f"\n2. Sum Validation (Allocated = Budget):")
    print(f"   ✅ All UIDs validated: {mismatches == 0}")
    if mismatches > 0:
        print(f"   ❌ Found {mismatches} mismatches")
    
    # 3. Allocation rule distribution
    rule_dist = db.query(
        NetBudgetAllocation.allocation_rule,
        func.count(NetBudgetAllocation.id).label('count')
    ).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).group_by(NetBudgetAllocation.allocation_rule).all()
    
    print(f"\n3. Allocation Rule Distribution:")
    for rule, cnt in rule_dist:
        print(f"   {rule}: {cnt} records")
    
    # 4. Entity coverage
    entity_count = db.query(
        NetBudgetAllocation.target_column
    ).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).distinct().count()
    
    print(f"\n4. Entity Coverage:")
    print(f"   Unique 02_* columns: {entity_count}")
    
    print("\n" + "=" * 100)
    print("✅ ALL TESTS COMPLETE")
    print("=" * 100)
    
finally:
    db.close()
