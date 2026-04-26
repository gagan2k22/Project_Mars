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

"""
Restore Verification Script
backend/scripts/verify_restore.py

Verifies that a database restore was successful by checking:
- Table counts
- Row counts
- Sample data integrity
- Foreign key relationships
"""
import sqlite3
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.utils.config import settings

def verify_restore(db_path=None):
    """Verify database restore integrity"""
    if not db_path:
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    
    print(f"Verifying database: {db_path}")
    print("=" * 60)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    results = {
        "tables": {},
        "errors": [],
        "warnings": []
    }
    
    # Expected tables
    expected_tables = [
        'service_master', 'fy_financials', 'users', 'roles', 'user_roles',
        'entity_master', 'tower_master', 'budget_head_master', 
        'po_entity_master', 'allocation_type_master', 'allocation_basis_master',
        'currency_master', 'import_batches', 'staging_budgets', 'staging_changes',
        'actual_approvals', 'allocations', 'boa_rows', 'boa_values',
        'activity_logs', 'audit_logs', 'remarks_history'
    ]
    
    # Check tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    actual_tables = [row[0] for row in cursor.fetchall()]
    
    for table in expected_tables:
        if table in actual_tables:
            # Count rows
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            results["tables"][table] = {"exists": True, "rows": count}
            print(f"✅ {table}: {count} rows")
        else:
            results["tables"][table] = {"exists": False, "rows": 0}
            results["errors"].append(f"Missing table: {table}")
            print(f"❌ {table}: MISSING")
    
    # Check critical data
    print("\n" + "=" * 60)
    print("Critical Data Checks:")
    print("=" * 60)
    
    # Check for admin user
    cursor.execute("SELECT COUNT(*) FROM users WHERE email LIKE '%admin%'")
    admin_count = cursor.fetchone()[0]
    if admin_count > 0:
        print(f"✅ Admin users found: {admin_count}")
    else:
        results["warnings"].append("No admin users found")
        print(f"⚠️  No admin users found")
    
    # Check for budget data
    cursor.execute("SELECT COUNT(*) FROM service_master")
    service_count = cursor.fetchone()[0]
    if service_count > 0:
        print(f"✅ Budget records found: {service_count}")
    else:
        results["warnings"].append("No budget records found")
        print(f"⚠️  No budget records found")
    
    # Check foreign key integrity
    print("\n" + "=" * 60)
    print("Foreign Key Integrity:")
    print("=" * 60)
    
    cursor.execute("PRAGMA foreign_key_check")
    fk_violations = cursor.fetchall()
    if not fk_violations:
        print("✅ No foreign key violations")
    else:
        results["errors"].append(f"Foreign key violations: {len(fk_violations)}")
        print(f"❌ Foreign key violations found: {len(fk_violations)}")
        for violation in fk_violations[:5]:  # Show first 5
            print(f"   {violation}")
    
    # Check for soft delete columns
    print("\n" + "=" * 60)
    print("Soft Delete Columns:")
    print("=" * 60)
    
    for table in ['service_master', 'users', 'fy_financials']:
        if table in actual_tables:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            has_deleted_at = 'deleted_at' in columns
            has_deleted_by = 'deleted_by' in columns
            
            if has_deleted_at and has_deleted_by:
                print(f"✅ {table}: Has soft delete columns")
            else:
                results["warnings"].append(f"{table}: Missing soft delete columns")
                print(f"⚠️  {table}: Missing soft delete columns")
    
    conn.close()
    
    # Summary
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY:")
    print("=" * 60)
    
    total_tables = len(expected_tables)
    existing_tables = sum(1 for t in results["tables"].values() if t["exists"])
    total_rows = sum(t["rows"] for t in results["tables"].values())
    
    print(f"Tables: {existing_tables}/{total_tables}")
    print(f"Total Rows: {total_rows}")
    print(f"Errors: {len(results['errors'])}")
    print(f"Warnings: {len(results['warnings'])}")
    
    if results["errors"]:
        print("\n❌ ERRORS:")
        for error in results["errors"]:
            print(f"   - {error}")
    
    if results["warnings"]:
        print("\n⚠️  WARNINGS:")
        for warning in results["warnings"]:
            print(f"   - {warning}")
    
    if not results["errors"]:
        print("\n✅ RESTORE VERIFICATION PASSED")
        return True
    else:
        print("\n❌ RESTORE VERIFICATION FAILED")
        return False

if __name__ == "__main__":
    success = verify_restore()
    sys.exit(0 if success else 1)
