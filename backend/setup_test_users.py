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


from app.database import SessionLocal
from app.models.schemas import User, Role, UserRole
import bcrypt

def setup_test_users():
    db = SessionLocal()
    try:
        # Get roles
        admin_role = db.query(Role).filter_by(name="Admin").first()
        super_admin_role = db.query(Role).filter_by(name="ADMIN").first()
        user_role = db.query(Role).filter_by(name="User").first()

        # Update global admin to Super Admin
        admin = db.query(User).filter_by(email="admin@example.com").first()
        if admin:
            if super_admin_role not in admin.roles:
                admin.roles.append(super_admin_role)
            print(f"Updated {admin.email} to Super Admin (ADMIN)")

        # Create Normal Admin (Admin only)
        norm_admin_email = "normal_admin@example.com"
        if not db.query(User).filter_by(email=norm_admin_email).first():
            hashed = bcrypt.hashpw("password123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            norm_admin = User(name="Normal Admin", email=norm_admin_email, password_hash=hashed)
            norm_admin.roles.append(admin_role)
            db.add(norm_admin)
            print(f"Created {norm_admin_email}")

        # Create Normal User
        user_email = "user@example.com"
        if not db.query(User).filter_by(email=user_email).first():
            hashed = bcrypt.hashpw("password123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            user = User(name="Regular User", email=user_email, password_hash=hashed)
            user.roles.append(user_role)
            db.add(user)
            print(f"Created {user_email}")

        db.commit()
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    setup_test_users()
