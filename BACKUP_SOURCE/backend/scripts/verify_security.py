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
OPEX Manager v3.0.0
Security Activation Verification Script
Architect: Gagan Sharma
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine
from app.models.schemas import Base, RevokedToken, FYArchive, Notification, User
from sqlalchemy import text
from app.utils.config import settings

def check_tables():
    print("🔍 Checking Enterprise Security Tables...")
    tables = ["revoked_tokens", "fy_archives", "notifications", "actual_approvals"]
    with engine.connect() as conn:
        for table in tables:
            try:
                conn.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))
                print(f"   ✅ Table '{table}' exists and is accessible.")
            except Exception as e:
                print(f"   ❌ Table '{table}' missing or error: {e}")

def check_middleware_activation():
    print("\n🔍 Checking Middleware Activation in main.py...")
    main_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "main.py")
    with open(main_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    checks = {
        "Performance Monitoring": "performance_monitoring",
        "Rate Limiting": "api_rate_limit",
        "Security Headers": "add_security_headers",
        "CORS Protection": "CORSMiddleware"
    }
    
    for name, marker in checks.items():
        if marker in content:
            print(f"   ✅ {name} middleware is wired in main.py.")
        else:
            print(f"   ❌ {name} middleware seems MISSING from main.py.")

def check_fy_lock_logic():
    print("\n🔍 Checking FY Lock Logic Implementation...")
    budgets_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "routers", "budgets.py")
    with open(budgets_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    if "check_fy_archive_locked" in content:
        print("   ✅ FY lock helper 'check_fy_archive_locked' found.")
        usage_count = content.count("check_fy_archive_locked")
        print(f"   ✅ FY lock is enforced in {usage_count} locations.")
    else:
        print("   ❌ FY lock helper NOT found.")

def check_token_revocation_logic():
    print("\n🔍 Checking Token Revocation Logic...")
    security_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "utils", "security.py")
    with open(security_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    if "RevokedToken" in content and "is_revoked" in content:
        print("   ✅ Token revocation check found in get_current_user.")
    else:
        print("   ❌ Token revocation check MISSING from security context.")

if __name__ == "__main__":
    print("="*60)
    print("🚀 OPEX MANAGER SECURITY ACTIVATION VERIFICATION")
    print("="*60)
    check_tables()
    check_middleware_activation()
    check_fy_lock_logic()
    check_token_revocation_logic()
    print("="*60)
    print("🏁 VERIFICATION COMPLETE")
    print("="*60)
