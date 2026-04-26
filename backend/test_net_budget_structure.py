"""
Direct test of Net Budget data structure from database
"""
import json
from app.database import SessionLocal
from app.models.schemas import ServiceMaster, FYFinancials, NetBudgetAllocation
from sqlalchemy import func

db = SessionLocal()

try:
    print("=" * 100)
    print("NET BUDGET DATA STRUCTURE VERIFICATION")
    print("=" * 100)
    
    fy = "FY2024"
    
    # Get sample services with their allocations
    print(f"\n📊 Sample Net Budget Report Data for {fy}")
    print("=" * 100)
    
    # Get first 5 services
    services = db.query(ServiceMaster).join(FYFinancials).filter(
        FYFinancials.fy == fy,
        ServiceMaster.deleted_at == None
    ).limit(5).all()
    
    for s in services:
        fin = next((f for f in s.financials if f.fy == fy), None)
        if not fin or fin.budget == 0:
            continue
        
        print(f"\n{'='*100}")
        print(f"UID: {s.uid}")
        print(f"Vendor: {s.vendor}")
        print(f"Service Description: {s.description[:50]}...")
        print(f"Tower: {s.tower}")
        print(f"Budget Head: {s.budget_head}")
        print(f"PO Entity: {s.po_entity}")
        print(f"Service Type: {s.service_type}")
        print(f"Allocation Basis: {s.allocation_basis or 'None'}")
        print(f"Gross Budget: ₹{fin.budget:,.0f}")
        print(f"\nAllocations (02_* columns):")
        print("-" * 100)
        
        # Get allocations
        allocs = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.uid == s.uid,
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET"
        ).all()
        
        total_allocated = 0
        for a in allocs:
            print(f"  {a.target_column:40s} : ₹{a.allocated_amount:>15,.0f}  ({a.allocation_pct:>6.2f}%)")
            total_allocated += a.allocated_amount
        
        print("-" * 100)
        print(f"  {'TOTAL ALLOCATED':40s} : ₹{total_allocated:>15,.0f}")
        print(f"  {'ORIGINAL BUDGET':40s} : ₹{fin.budget:>15,.0f}")
        
        if abs(total_allocated - fin.budget) < 0.01:
            print(f"  ✅ VALIDATION: PASS (Allocated = Budget)")
        else:
            print(f"  ❌ VALIDATION: FAIL (Difference: ₹{abs(total_allocated - fin.budget):,.2f})")
    
    # Show all unique columns
    print(f"\n\n{'='*100}")
    print("ALL 02_* COLUMNS IN DATABASE")
    print("=" * 100)
    
    columns = db.query(NetBudgetAllocation.target_column).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "BUDGET"
    ).distinct().order_by(NetBudgetAllocation.target_column).all()
    
    for i, (col,) in enumerate(columns, 1):
        # Get count and sum for this column
        stats = db.query(
            func.count(NetBudgetAllocation.id).label('count'),
            func.sum(NetBudgetAllocation.allocated_amount).label('total')
        ).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET",
            NetBudgetAllocation.target_column == col
        ).first()
        
        print(f"{i:2d}. {col:45s} : {stats.count:4d} records, Total: ₹{stats.total:>15,.0f}")
    
    print(f"\n✅ Total unique 02_* columns: {len(columns)}")
    
    # Verify frontend compatibility
    print(f"\n\n{'='*100}")
    print("FRONTEND DATA STRUCTURE SIMULATION")
    print("=" * 100)
    
    # Simulate what the API would return
    sample_service = services[0]
    fin = next((f for f in sample_service.financials if f.fy == fy), None)
    
    if fin:
        # Build row as API would
        row = {
            "id": sample_service.id,
            "uid": sample_service.uid,
            "vendor": sample_service.vendor,
            "service_description": sample_service.description,
            "tower": sample_service.tower,
            "budget_head": sample_service.budget_head,
            "po_entity": sample_service.po_entity,
            "allocation_basis": sample_service.allocation_basis or "Dedicated",
            "service_type": sample_service.service_type,
            "budget": fin.budget
        }
        
        # Add allocations
        allocs = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.uid == sample_service.uid,
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "BUDGET"
        ).all()
        
        for a in allocs:
            row[a.target_column] = a.allocated_amount
        
        print("\nSample API Response Row:")
        print(json.dumps(row, indent=2, default=str))
    
    print(f"\n{'='*100}")
    print("✅ DATA STRUCTURE VERIFICATION COMPLETE")
    print("=" * 100)
    
finally:
    db.close()
