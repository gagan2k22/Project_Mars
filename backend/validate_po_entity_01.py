"""
PO Entity 01 Allocation Validation Script
Verifies that allocation records are correctly created and stored in the database
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from app.models.schemas import NetBudgetAllocation, ServiceMaster, FYFinancials
from app.database import get_db
from app.utils.config import settings
from tabulate import tabulate

def validate_po_entity_allocations(fy="FY2025"):
    """
    Validate PO Entity 01 allocations for a given fiscal year
    """
    print("="*80)
    print(f"PO ENTITY 01 ALLOCATION VALIDATION - {fy}")
    print("="*80)
    print()
    
    # Create database session
    from app.database import SessionLocal
    db = SessionLocal()
    
    try:
        # Test 1: Check if PO_ENTITY allocations exist
        print("📊 TEST 1: Checking PO_ENTITY allocation records...")
        po_entity_count = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY"
        ).count()
        
        print(f"   Total PO_ENTITY allocation records: {po_entity_count}")
        
        if po_entity_count == 0:
            print("   ❌ FAIL: No PO_ENTITY allocations found!")
            print("   Run allocation service first: AllocationService.run_allocation(db, fy, 'PO_ENTITY')")
            return False
        else:
            print(f"   ✅ PASS: Found {po_entity_count} PO_ENTITY allocation records")
        
        print()
        
        # Test 2: Check for PO Entity 01 specifically
        print("📊 TEST 2: Checking for PO Entity 01 allocations...")
        po_01_allocations = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.target_column.like("01_%")
        ).all()
        
        po_01_count = len(po_01_allocations)
        print(f"   Total allocations to PO Entity 01: {po_01_count}")
        
        if po_01_count == 0:
            print("   ⚠️  WARNING: No allocations to PO Entity 01 found")
            print("   This may be expected if no services are allocated to entity 01")
        else:
            print(f"   ✅ PASS: Found {po_01_count} allocations to PO Entity 01")
            
            # Show sample records
            print("\n   Sample PO Entity 01 allocations:")
            sample_data = []
            for alloc in po_01_allocations[:5]:
                sample_data.append([
                    alloc.uid,
                    alloc.po_entity,
                    alloc.target_column,
                    f"{alloc.allocation_pct:.2f}%",
                    f"{alloc.allocated_amount:,.2f}",
                    alloc.allocation_rule
                ])
            
            print(tabulate(sample_data, 
                          headers=["UID", "PO Entity", "Target Column", "Allocation %", "Amount", "Rule"],
                          tablefmt="grid"))
        
        print()
        
        # Test 3: Check for Shared services with allocation to 01
        print("📊 TEST 3: Checking Shared services with PO Entity 01 allocation...")
        shared_with_01 = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.service_type == "SHARED",
            NetBudgetAllocation.target_column.like("01_%")
        ).all()
        
        shared_01_count = len(shared_with_01)
        print(f"   Shared services with PO Entity 01 allocation: {shared_01_count}")
        
        if shared_01_count > 0:
            print(f"   ✅ PASS: Found {shared_01_count} Shared services allocated to entity 01")
            
            # Show details
            print("\n   Shared services allocated to PO Entity 01:")
            shared_data = []
            for alloc in shared_with_01[:10]:
                shared_data.append([
                    alloc.uid,
                    alloc.allocation_basis or "N/A",
                    f"{alloc.allocation_pct:.2f}%",
                    f"{alloc.allocated_amount:,.2f}"
                ])
            
            print(tabulate(shared_data,
                          headers=["UID", "Allocation Basis", "Allocation %", "Amount"],
                          tablefmt="grid"))
        else:
            print("   ℹ️  INFO: No Shared services allocated to PO Entity 01")
        
        print()
        
        # Test 4: Verify allocation percentages sum to 100% for Shared services
        print("📊 TEST 4: Validating allocation percentage totals...")
        
        # Get all Shared UIDs
        shared_uids = db.query(NetBudgetAllocation.uid).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.service_type == "SHARED"
        ).distinct().all()
        
        shared_uids = [uid[0] for uid in shared_uids]
        
        validation_errors = []
        for uid in shared_uids[:20]:  # Check first 20
            total_pct = db.query(func.sum(NetBudgetAllocation.allocation_pct)).filter(
                NetBudgetAllocation.uid == uid,
                NetBudgetAllocation.fy == fy,
                NetBudgetAllocation.allocation_type == "PO_ENTITY"
            ).scalar() or 0.0
            
            if abs(total_pct - 100.0) > 0.01:
                validation_errors.append((uid, total_pct))
        
        if validation_errors:
            print(f"   ❌ FAIL: Found {len(validation_errors)} UIDs with incorrect percentage totals:")
            for uid, total in validation_errors[:5]:
                print(f"      - {uid}: {total:.2f}% (expected 100%)")
        else:
            print(f"   ✅ PASS: All checked Shared services have 100% total allocation")
        
        print()
        
        # Test 5: Check for zero-value allocations
        print("📊 TEST 5: Checking for valid zero-value allocations...")
        zero_pct_allocations = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.allocation_pct == 0.0
        ).count()
        
        print(f"   Allocations with 0% allocation: {zero_pct_allocations}")
        print("   ℹ️  INFO: Zero values are valid and should be displayed as '0.00%'")
        
        print()
        
        # Test 6: Check all possible target columns
        print("📊 TEST 6: Checking target column coverage...")
        all_target_cols = db.query(NetBudgetAllocation.target_column).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY"
        ).distinct().all()
        
        target_cols = sorted([col[0] for col in all_target_cols])
        print(f"   Unique target columns found: {len(target_cols)}")
        
        # Check for 01_ columns
        col_01 = [col for col in target_cols if col.startswith("01_")]
        print(f"   Columns starting with '01_': {len(col_01)}")
        
        if col_01:
            print(f"   ✅ PASS: Found 01_ columns: {', '.join(col_01[:5])}")
        else:
            print("   ❌ FAIL: No 01_ columns found!")
        
        print()
        print("="*80)
        print("VALIDATION COMPLETE")
        print("="*80)
        
        return True
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    import sys
    fy = sys.argv[1] if len(sys.argv) > 1 else "FY2025"
    validate_po_entity_allocations(fy)
