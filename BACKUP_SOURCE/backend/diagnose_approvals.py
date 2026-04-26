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
Diagnostic Script - Verify Pending Approvals Fix
Checks user roles and pending approvals to help debug the notification badge issue
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models.schemas import User, ActualApproval
from sqlalchemy import func

def main():
    db = SessionLocal()
    
    print("=" * 80)
    print("PENDING APPROVALS DIAGNOSTIC REPORT")
    print("=" * 80)
    print()
    
    # 1. Check all users and their roles
    print("1. USER ROLES:")
    print("-" * 80)
    users = db.query(User).all()
    for user in users:
        roles = [role.name for role in user.roles]
        print(f"   Email: {user.email}")
        print(f"   Roles: {', '.join(roles) if roles else 'NO ROLES'}")
        print(f"   Active: {user.is_active}")
        print()
    
    # 2. Check pending approvals
    print("2. PENDING APPROVALS:")
    print("-" * 80)
    pending = db.query(ActualApproval).filter(
        ActualApproval.status == "PENDING_APPROVAL"
    ).all()
    
    if not pending:
        print("   ✅ No pending approvals found")
    else:
        print(f"   Total Pending: {len(pending)}")
        print()
        for approval in pending:
            print(f"   Approval ID: {approval.id}")
            print(f"   FY: {approval.fy}")
            print(f"   Service ID: {approval.service_id}")
            print(f"   Budget: {approval.budget_amount}")
            print(f"   Requested Actual: {approval.requested_actual}")
            print(f"   Exceeds By: {approval.requested_actual - approval.budget_amount}")
            print(f"   Requested By: {approval.requested_by}")
            print(f"   Requested At: {approval.requested_at}")
            print()
    
    # 3. Count by fiscal year
    print("3. PENDING APPROVALS BY FISCAL YEAR:")
    print("-" * 80)
    fy_counts = db.query(
        ActualApproval.fy,
        func.count(ActualApproval.id).label('count')
    ).filter(
        ActualApproval.status == "PENDING_APPROVAL"
    ).group_by(ActualApproval.fy).all()
    
    if not fy_counts:
        print("   ✅ No pending approvals in any fiscal year")
    else:
        for fy, count in fy_counts:
            print(f"   {fy}: {count} pending")
    print()
    
    # 4. Check all approval statuses
    print("4. ALL APPROVAL STATUSES:")
    print("-" * 80)
    status_counts = db.query(
        ActualApproval.status,
        func.count(ActualApproval.id).label('count')
    ).group_by(ActualApproval.status).all()
    
    if not status_counts:
        print("   ✅ No approval records found")
    else:
        for status, count in status_counts:
            print(f"   {status}: {count}")
    print()
    
    # 5. Recommendations
    print("5. RECOMMENDATIONS:")
    print("-" * 80)
    
    admin_users = [u for u in users if any(r.name in ['Admin', 'ADMIN'] for r in u.roles)]
    if not admin_users:
        print("   ⚠️  WARNING: No admin users found!")
        print("   → Create an admin user to test the notification badge")
    else:
        print(f"   ✅ Found {len(admin_users)} admin user(s)")
        for user in admin_users:
            roles = [r.name for r in user.roles]
            print(f"      - {user.email} ({', '.join(roles)})")
    
    print()
    
    if not pending:
        print("   ℹ️  INFO: No pending approvals")
        print("   → Create a test approval to see the notification badge:")
        print("      1. Login as regular user")
        print("      2. Update Actual > Budget in PO Details")
        print("      3. Login as admin to see notification badge")
    else:
        print(f"   ✅ {len(pending)} pending approval(s) ready for testing")
    
    print()
    print("=" * 80)
    print("END OF DIAGNOSTIC REPORT")
    print("=" * 80)
    
    db.close()

if __name__ == "__main__":
    main()
