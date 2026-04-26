"""
PO Entity 01 Allocation - Test Cases
Tests the three critical scenarios from the requirements
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.schemas import NetBudgetAllocation, ServiceMaster, FYFinancials
from app.database import SessionLocal
from tabulate import tabulate

def test_case_1_shared_with_01_allocation(db, fy="FY2025"):
    """
    Test Case 1: Shared UID with 01 allocation (e.g., 20%)
    Expected: PO Entity 01 should be visible with correct percentage
    """
    print("\n" + "="*80)
    print("TEST CASE 1: Shared UID with PO Entity 01 Allocation")
    print("="*80)
    
    # Find a Shared service with allocation to entity 01
    allocation = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY",
        NetBudgetAllocation.service_type == "SHARED",
        NetBudgetAllocation.target_column.like("01_%"),
        NetBudgetAllocation.allocation_pct > 0
    ).first()
    
    if not allocation:
        print("❌ FAIL: No Shared service with PO Entity 01 allocation found")
        print("   This test requires at least one Shared service allocated to entity 01")
        return False
    
    uid = allocation.uid
    print(f"\nTesting UID: {uid}")
    print(f"Service Type: {allocation.service_type}")
    print(f"Allocation Basis: {allocation.allocation_basis}")
    
    # Get all allocations for this UID
    all_allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.uid == uid,
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY"
    ).order_by(NetBudgetAllocation.target_column).all()
    
    print(f"\nTotal allocations for this UID: {len(all_allocations)}")
    
    # Display allocation breakdown
    table_data = []
    total_pct = 0.0
    entity_01_found = False
    
    for alloc in all_allocations:
        table_data.append([
            alloc.po_entity,
            alloc.target_column,
            f"{alloc.allocation_pct:.2f}%",
            f"{alloc.allocated_amount:,.2f}"
        ])
        total_pct += alloc.allocation_pct
        
        if alloc.target_column.startswith("01_"):
            entity_01_found = True
    
    print("\nAllocation Breakdown:")
    print(tabulate(table_data, 
                  headers=["PO Entity", "Target Column", "Allocation %", "Amount"],
                  tablefmt="grid"))
    
    print(f"\nTotal Allocation: {total_pct:.2f}%")
    
    # Validation
    if entity_01_found:
        print("✅ PASS: PO Entity 01 allocation is present")
    else:
        print("❌ FAIL: PO Entity 01 allocation is missing")
        return False
    
    if abs(total_pct - 100.0) < 0.01:
        print("✅ PASS: Total allocation is 100%")
    else:
        print(f"❌ FAIL: Total allocation is {total_pct:.2f}%, expected 100%")
        return False
    
    return True

def test_case_2_shared_with_01_zero(db, fy="FY2025"):
    """
    Test Case 2: Shared UID where 01 = 0%
    Expected: PO Entity 01 should display 0.00%, not blank
    """
    print("\n" + "="*80)
    print("TEST CASE 2: Shared UID with PO Entity 01 = 0%")
    print("="*80)
    
    # Find a Shared service with 0% allocation to entity 01
    allocation = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY",
        NetBudgetAllocation.service_type == "SHARED",
        NetBudgetAllocation.target_column.like("01_%"),
        NetBudgetAllocation.allocation_pct == 0.0
    ).first()
    
    if not allocation:
        print("ℹ️  INFO: No Shared service with 0% allocation to entity 01 found")
        print("   This is acceptable if all services have non-zero allocations")
        return True
    
    uid = allocation.uid
    print(f"\nTesting UID: {uid}")
    print(f"Service Type: {allocation.service_type}")
    
    # Get all allocations for this UID
    all_allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.uid == uid,
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY"
    ).order_by(NetBudgetAllocation.target_column).all()
    
    # Display allocation breakdown
    table_data = []
    entity_01_pct = None
    
    for alloc in all_allocations:
        table_data.append([
            alloc.po_entity,
            alloc.target_column,
            f"{alloc.allocation_pct:.2f}%",
            f"{alloc.allocated_amount:,.2f}"
        ])
        
        if alloc.target_column.startswith("01_"):
            entity_01_pct = alloc.allocation_pct
    
    print("\nAllocation Breakdown:")
    print(tabulate(table_data,
                  headers=["PO Entity", "Target Column", "Allocation %", "Amount"],
                  tablefmt="grid"))
    
    # Validation
    if entity_01_pct is not None:
        print(f"✅ PASS: PO Entity 01 record exists with {entity_01_pct:.2f}%")
        print("   Frontend should display this as '0.00%', not blank")
        return True
    else:
        print("❌ FAIL: PO Entity 01 record is missing")
        return False

def test_case_3_dedicated_uid(db, fy="FY2025"):
    """
    Test Case 3: Dedicated UID
    Expected: 100% allocation to UID's PO Entity
    """
    print("\n" + "="*80)
    print("TEST CASE 3: Dedicated UID")
    print("="*80)
    
    # Find a Dedicated service
    allocation = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY",
        NetBudgetAllocation.service_type == "DEDICATED"
    ).first()
    
    if not allocation:
        print("❌ FAIL: No Dedicated service found")
        return False
    
    uid = allocation.uid
    print(f"\nTesting UID: {uid}")
    print(f"Service Type: {allocation.service_type}")
    print(f"PO Entity: {allocation.po_entity}")
    
    # Get all allocations for this UID
    all_allocations = db.query(NetBudgetAllocation).filter(
        NetBudgetAllocation.uid == uid,
        NetBudgetAllocation.fy == fy,
        NetBudgetAllocation.allocation_type == "PO_ENTITY"
    ).all()
    
    print(f"\nTotal allocations for this UID: {len(all_allocations)}")
    
    # Display allocation breakdown
    table_data = []
    for alloc in all_allocations:
        table_data.append([
            alloc.po_entity,
            alloc.target_column,
            f"{alloc.allocation_pct:.2f}%",
            f"{alloc.allocated_amount:,.2f}",
            alloc.allocation_rule
        ])
    
    print("\nAllocation Breakdown:")
    print(tabulate(table_data,
                  headers=["PO Entity", "Target Column", "Allocation %", "Amount", "Rule"],
                  tablefmt="grid"))
    
    # Validation
    if len(all_allocations) == 1:
        print("✅ PASS: Exactly one allocation record (as expected for Dedicated)")
    else:
        print(f"❌ FAIL: Found {len(all_allocations)} allocations, expected 1")
        return False
    
    if all_allocations[0].allocation_pct == 100.0:
        print("✅ PASS: Allocation is 100%")
    else:
        print(f"❌ FAIL: Allocation is {all_allocations[0].allocation_pct}%, expected 100%")
        return False
    
    if all_allocations[0].allocation_rule == "Dedicated":
        print("✅ PASS: Allocation rule is 'Dedicated'")
    else:
        print(f"⚠️  WARNING: Allocation rule is '{all_allocations[0].allocation_rule}', expected 'Dedicated'")
    
    return True

def run_all_tests(fy="FY2025"):
    """
    Run all test cases
    """
    print("="*80)
    print("PO ENTITY 01 ALLOCATION - TEST SUITE")
    print(f"Fiscal Year: {fy}")
    print("="*80)
    
    db = SessionLocal()
    
    try:
        results = {
            "Test Case 1": test_case_1_shared_with_01_allocation(db, fy),
            "Test Case 2": test_case_2_shared_with_01_zero(db, fy),
            "Test Case 3": test_case_3_dedicated_uid(db, fy)
        }
        
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name}: {status}")
        
        all_passed = all(results.values())
        
        print("\n" + "="*80)
        if all_passed:
            print("🎉 ALL TESTS PASSED")
        else:
            print("❌ SOME TESTS FAILED")
        print("="*80)
        
        return all_passed
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    import sys
    fy = sys.argv[1] if len(sys.argv) > 1 else "FY2025"
    success = run_all_tests(fy)
    sys.exit(0 if success else 1)
