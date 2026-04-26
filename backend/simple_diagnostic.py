"""
Simple Diagnostic Script for PO Entity 01 (Windows Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def simple_diagnostic(fy="FY2025"):
    """
    Simple diagnostic check for PO Entity 01 allocations (Windows compatible)
    """
    print("="*80)
    print("PO ENTITY 01 - DIAGNOSTIC CHECK")
    print(f"Fiscal Year: {fy}")
    print("="*80)
    print()
    
    try:
        from app.database import SessionLocal
        from app.models.schemas import NetBudgetAllocation
        from sqlalchemy import func
        
        db = SessionLocal()
        
        # Check 1: Do PO_ENTITY allocations exist?
        print("[1] Checking for PO_ENTITY allocations...")
        po_count = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY"
        ).count()
        
        if po_count == 0:
            print(f"    [FAIL] NO PO_ENTITY allocations found for {fy}")
            print("    ACTION: Run AllocationService.run_allocation(db, fy, 'PO_ENTITY')")
            db.close()
            return False
        else:
            print(f"    [PASS] Found {po_count} PO_ENTITY allocation records")
        
        # Check 2: Are there allocations to entity 01?
        print("\n[2] Checking for PO Entity 01 allocations...")
        po_01_count = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.target_column.like("01_%")
        ).count()
        
        if po_01_count == 0:
            print("    [WARN] No allocations to PO Entity 01")
            print("    This may be expected if no services are allocated to entity 01")
        else:
            print(f"    [PASS] Found {po_01_count} allocations to PO Entity 01")
            
            # Show a sample
            sample = db.query(NetBudgetAllocation).filter(
                NetBudgetAllocation.fy == fy,
                NetBudgetAllocation.allocation_type == "PO_ENTITY",
                NetBudgetAllocation.target_column.like("01_%")
            ).first()
            
            print(f"\n    Sample allocation:")
            print(f"    - UID: {sample.uid}")
            print(f"    - PO Entity: {sample.po_entity}")
            print(f"    - Target Column: {sample.target_column}")
            print(f"    - Allocation: {sample.allocation_pct:.2f}%")
            print(f"    - Amount: {sample.allocated_amount:,.2f}")
        
        # Check 3: Test the API response structure
        print("\n[3] Testing PO entity master module...")
        try:
            from app.utils.po_entity_master import get_all_entity_columns
            
            all_01_cols = get_all_entity_columns(prefix="01")
            all_02_cols = get_all_entity_columns(prefix="02")
            
            print(f"    [PASS] PO entity master loaded successfully")
            print(f"    - Total 01 columns: {len(all_01_cols)}")
            print(f"    - Total 02 columns: {len(all_02_cols)}")
            print(f"    - Sample 01 columns: {', '.join(all_01_cols[:3])}")
            
        except ImportError as e:
            print(f"    [FAIL] Failed to import po_entity_master: {e}")
            print("    ACTION: Ensure backend/app/utils/po_entity_master.py exists")
            db.close()
            return False
        
        # Check 4: Verify percentage totals for Shared services
        print("\n[4] Validating Shared service allocations...")
        
        # Get a sample Shared UID
        shared_alloc = db.query(NetBudgetAllocation).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY",
            NetBudgetAllocation.service_type == "SHARED"
        ).first()
        
        if shared_alloc:
            uid = shared_alloc.uid
            total_pct = db.query(func.sum(NetBudgetAllocation.allocation_pct)).filter(
                NetBudgetAllocation.uid == uid,
                NetBudgetAllocation.fy == fy,
                NetBudgetAllocation.allocation_type == "PO_ENTITY"
            ).scalar() or 0.0
            
            print(f"    Sample Shared UID: {uid}")
            print(f"    Total allocation: {total_pct:.2f}%")
            
            if abs(total_pct - 100.0) < 0.01:
                print("    [PASS] Allocation totals 100%")
            else:
                print(f"    [WARN] Allocation totals {total_pct:.2f}% (expected 100%)")
        else:
            print("    [INFO] No Shared services found")
        
        # Check 5: Verify column naming consistency
        print("\n[5] Checking column naming consistency...")
        
        distinct_cols = db.query(NetBudgetAllocation.target_column).filter(
            NetBudgetAllocation.fy == fy,
            NetBudgetAllocation.allocation_type == "PO_ENTITY"
        ).distinct().all()
        
        actual_cols = sorted([col[0] for col in distinct_cols])
        
        # Check if all actual columns are in the master list
        all_possible_cols = get_all_entity_columns(prefix="01")
        
        unexpected_cols = [col for col in actual_cols if col not in all_possible_cols]
        
        if unexpected_cols:
            print(f"    [WARN] Found unexpected columns: {unexpected_cols}")
            print("    These columns may not display correctly in the UI")
        else:
            print(f"    [PASS] All {len(actual_cols)} columns match master list")
        
        db.close()
        
        print("\n" + "="*80)
        print("DIAGNOSTIC COMPLETE")
        print("="*80)
        print("\n[PASS] System appears to be configured correctly")
        print("\nNext steps:")
        print("1. Start the backend server")
        print("2. Start the frontend server")
        print("3. Test the Net Budget page in the UI")
        print("4. Verify PO Entity 01 column is visible")
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import sys
    fy = sys.argv[1] if len(sys.argv) > 1 else "FY2025"
    success = simple_diagnostic(fy)
    sys.exit(0 if success else 1)
