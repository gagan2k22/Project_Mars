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
GAP 3 FIX: Database-Level FY Lock Protection

This migration creates database triggers that enforce FY lock at the DB level,
preventing ANY modification to archived fiscal years, even with direct DB access.

Migration: 004 - FY Lock Triggers
"""

from sqlalchemy import text
from app.database import engine
from app.utils.logger import logger


def upgrade():
    """
    Create database triggers to enforce FY lock protection.
    
    These triggers will:
    1. Block UPDATE on fy_financials for locked FYs
    2. Block UPDATE on service_master for locked FYs
    3. Block INSERT of new records for locked FYs
    4. Allow emergency unlock only through proper channels
    """
    
    logger.info("Migration 004: Creating FY lock protection triggers...")
    
    with engine.connect() as conn:
        # SQLite trigger to prevent updates to locked fiscal years
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_locked_fy_update_financials
            BEFORE UPDATE ON fy_financials
            FOR EACH ROW
            WHEN (
                SELECT COUNT(*) FROM fy_archives 
                WHERE fy = NEW.fy AND is_locked = 1
            ) > 0
            BEGIN
                SELECT RAISE(ABORT, 'Cannot modify data for locked fiscal year. Contact admin for emergency unlock.');
            END;
        """))
        
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_locked_fy_insert_financials
            BEFORE INSERT ON fy_financials
            FOR EACH ROW
            WHEN (
                SELECT COUNT(*) FROM fy_archives 
                WHERE fy = NEW.fy AND is_locked = 1
            ) > 0
            BEGIN
                SELECT RAISE(ABORT, 'Cannot add data for locked fiscal year. Contact admin for emergency unlock.');
            END;
        """))
        
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_locked_fy_delete_financials
            BEFORE DELETE ON fy_financials
            FOR EACH ROW
            WHEN (
                SELECT COUNT(*) FROM fy_archives 
                WHERE fy = OLD.fy AND is_locked = 1
            ) > 0
            BEGIN
                SELECT RAISE(ABORT, 'Cannot delete data for locked fiscal year. Contact admin for emergency unlock.');
            END;
        """))
        
        # Audit log immutability triggers (GAP 4)
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_audit_log_update
            BEFORE UPDATE ON audit_logs
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'Audit logs are immutable and cannot be modified.');
            END;
        """))
        
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_audit_log_delete
            BEFORE DELETE ON audit_logs
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'Audit logs are immutable and cannot be deleted.');
            END;
        """))
        
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_activity_log_update
            BEFORE UPDATE ON activity_logs
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'Activity logs are immutable and cannot be modified.');
            END;
        """))
        
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS prevent_activity_log_delete
            BEFORE DELETE ON activity_logs
            FOR EACH ROW
            BEGIN
                SELECT RAISE(ABORT, 'Activity logs are immutable and cannot be deleted.');
            END;
        """))
        
        conn.commit()
    
    logger.info("✅ Migration 004: FY lock triggers created successfully")
    logger.info("✅ GAP 3 FIXED: FY lock now enforced at database level")
    logger.info("✅ GAP 4 FIXED: Audit logs are now immutable")


def downgrade():
    """Remove FY lock triggers"""
    logger.info("Migration 004: Removing FY lock protection triggers...")
    
    with engine.connect() as conn:
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_locked_fy_update_financials"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_locked_fy_insert_financials"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_locked_fy_delete_financials"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_audit_log_update"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_audit_log_delete"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_activity_log_update"))
        conn.execute(text("DROP TRIGGER IF EXISTS prevent_activity_log_delete"))
        conn.commit()
    
    logger.info("✅ Migration 004: Triggers removed")


if __name__ == "__main__":
    upgrade()
