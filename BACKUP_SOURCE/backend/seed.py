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
backend/seed.py
Database Seeder for initial roles and admin user
"""
import bcrypt
from app.database import SessionLocal, engine, Base
from app.models.schemas import Role, User, UserRole

def seed():
    print("Seeding database...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    try:
        # 1. Seed Roles
        roles = ["ADMIN", "Admin", "User", "Viewer"]
        for role_name in roles:
            if not db.query(Role).filter_by(name=role_name).first():
                db.add(Role(name=role_name))
        db.commit()
        
        # 2. Seed Admin User
        admin_email = "admin@example.com"
        if not db.query(User).filter_by(email=admin_email).first():
            password = "password123"  # Fixed: Changed from admin123 to match UI demo credentials
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            user = User(name="Global Admin", email=admin_email, password_hash=hashed)
            db.add(user)
            db.commit()
            
            # Assign ADMIN Role (Super Admin)
            admin_role = db.query(Role).filter_by(name="ADMIN").first()
            user.roles.append(admin_role)
            # Also assign regular Admin role for backward compatibility
            reg_admin_role = db.query(Role).filter_by(name="Admin").first()
            user.roles.append(reg_admin_role)
            db.commit()
            print(f"Created admin user: {admin_email} / {password}")
        
        # 3. Seed System Settings
        from app.models.schemas import SystemSetting
        if not db.query(SystemSetting).filter_by(key="recalculation_mode").first():
            db.add(SystemSetting(
                key="recalculation_mode", 
                value="AUTO", 
                description="Controls net budget allocation timing: AUTO (on save) or MANUAL (finance-controlled)"
            ))
            db.commit()
            print("Seeded system setting: recalculation_mode = AUTO")
        
        print("Seeding complete successfully.")
    except Exception as e:
        print(f"Seeding failed: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed()

