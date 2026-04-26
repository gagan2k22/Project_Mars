"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

Admin Role Consolidation Migration
Consolidates "Admin" and "ADMIN" roles into single "ADMIN" role
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import engine, SessionLocal
from app.utils.logger import logger

def migrate_admin_roles():
    """
    Consolidate admin roles:
    1. Ensure ADMIN role exists
    2. Update users with "Admin" role to "ADMIN"
    3. Optionally remove old "Admin" role
    """
    db = SessionLocal()
    
    try:
        logger.info("="*80)
        logger.info("ADMIN ROLE CONSOLIDATION MIGRATION")
        logger.info("="*80)
        
        # Step 1: Ensure ADMIN role exists
        logger.info("\n📝 Step 1: Ensuring ADMIN role exists...")
        
        # Check if ADMIN role already exists
        admin_role = db.execute(text("SELECT id, name FROM roles WHERE name = 'ADMIN'")).fetchone()
        
        if not admin_role:
            # Create ADMIN role
            db.execute(text("INSERT INTO roles (name) VALUES ('ADMIN')"))
            db.commit()
            admin_role = db.execute(text("SELECT id, name FROM roles WHERE name = 'ADMIN'")).fetchone()
            logger.info(f"✅ ADMIN role created (ID: {admin_role[0]})")
        else:
            logger.info(f"✅ ADMIN role exists (ID: {admin_role[0]})")
        
        # Step 2: Check for old "Admin" role
        logger.info("\n📝 Step 2: Checking for old 'Admin' role...")
        old_admin_role = db.execute(text("SELECT id, name FROM roles WHERE name = 'Admin'")).fetchone()
        
        if old_admin_role:
            logger.info(f"⚠️  Found old 'Admin' role (ID: {old_admin_role[0]})")
            
            # Step 3: Count users with old role
            user_count = db.execute(text("""
                SELECT COUNT(*) 
                FROM user_roles 
                WHERE role_id = :old_role_id
            """), {"old_role_id": old_admin_role[0]}).scalar()
            
            logger.info(f"📊 Found {user_count} users with old 'Admin' role")
            
            if user_count > 0:
                # Step 4: Update users to new ADMIN role
                logger.info("\n📝 Step 3: Migrating users to ADMIN role...")
                db.execute(text("""
                    UPDATE user_roles
                    SET role_id = :new_role_id
                    WHERE role_id = :old_role_id
                """), {
                    "new_role_id": admin_role[0],
                    "old_role_id": old_admin_role[0]
                })
                db.commit()
                logger.info(f"✅ Migrated {user_count} users to ADMIN role")
                
                # Step 5: Verify migration
                logger.info("\n📝 Step 4: Verifying migration...")
                remaining = db.execute(text("""
                    SELECT COUNT(*) 
                    FROM user_roles 
                    WHERE role_id = :old_role_id
                """), {"old_role_id": old_admin_role[0]}).scalar()
                
                if remaining == 0:
                    logger.info("✅ All users successfully migrated")
                    
                    # Step 6: Delete old role
                    logger.info("\n📝 Step 5: Removing old 'Admin' role...")
                    db.execute(text("DELETE FROM roles WHERE id = :old_role_id"), 
                              {"old_role_id": old_admin_role[0]})
                    db.commit()
                    logger.info("✅ Old 'Admin' role removed")
                else:
                    logger.warning(f"⚠️  {remaining} users still have old role - not deleting")
            else:
                logger.info("✅ No users to migrate")
                # Delete empty old role
                db.execute(text("DELETE FROM roles WHERE id = :old_role_id"), 
                          {"old_role_id": old_admin_role[0]})
                db.commit()
                logger.info("✅ Removed unused old 'Admin' role")
        else:
            logger.info("✅ No old 'Admin' role found - already consolidated")
        
        # Step 7: Show final role distribution
        logger.info("\n📊 Final Role Distribution:")
        roles = db.execute(text("""
            SELECT r.name, COUNT(ur.user_id) as user_count
            FROM roles r
            LEFT JOIN user_roles ur ON r.id = ur.role_id
            GROUP BY r.name
            ORDER BY r.name
        """)).fetchall()
        
        for role in roles:
            logger.info(f"   {role[0]}: {role[1]} users")
        
        logger.info("\n" + "="*80)
        logger.info("✅ MIGRATION COMPLETE")
        logger.info("="*80)
        
        return True
        
    except Exception as e:
        logger.error(f"\n❌ Migration failed: {str(e)}")
        db.rollback()
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    print("\n🚀 Starting Admin Role Consolidation Migration...\n")
    success = migrate_admin_roles()
    
    if success:
        print("\n✅ Migration completed successfully!")
        print("\n📝 Next steps:")
        print("   1. Restart the backend server")
        print("   2. Test admin access")
        print("   3. Verify all admin features work")
        sys.exit(0)
    else:
        print("\n❌ Migration failed! Check logs above.")
        sys.exit(1)
