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


import sqlite3
import os
from app.utils.config import settings
from app.utils.logger import logger

def run_migrations():
    """Run all database migrations in order"""
    logger.info("Starting database migrations...")
    
    # Run soft delete migration first
    try:
        from migrations.migration_001_add_soft_deletes import run_migration as run_soft_delete_migration
        logger.info("Running Migration 001: Add Soft Deletes...")
        run_soft_delete_migration()
    except ImportError:
        logger.info("Migration 001 not found, skipping...")
    except Exception as e:
        logger.error(f"Migration 001 failed: {e}")
        raise e
    
    # Run approval enhancements migration
    try:
        from migrations.add_approval_enhancements import run_migration as run_approval_enhancements
        logger.info("Running Migration: Approval Workflow Enhancements...")
        run_approval_enhancements()
    except ImportError:
        logger.info("add_approval_enhancements migration not found, skipping...")
    except Exception as e:
        logger.error(f"Approval enhancements migration failed: {e}")
        raise e
    
    # Run token revocation migration
    try:
        from migrations.migration_003_token_revocation import run_migration as run_token_revocation
        logger.info("Running Migration 003: Token Revocation...")
        run_token_revocation()
    except ImportError:
        logger.info("Migration 003 not found, skipping...")
    except Exception as e:
        logger.error(f"Migration 003 failed: {e}")
        raise e
    
    # Run existing migrations
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        logger.info(f"Database file {db_path} not found. SQLAlchemy will create it.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # 1. Check service_master columns
        cursor.execute("PRAGMA table_info(service_master)")
        columns = [row[1] for row in cursor.fetchall()]
        
        new_columns = {
            "pr_number": "VARCHAR",
            "pr_date": "DATETIME",
            "po_number": "VARCHAR",
            "po_date": "DATETIME",
            "updated_at": "DATETIME"
        }

        for col, col_type in new_columns.items():
            if col not in columns:
                logger.info(f"Adding column {col} to service_master...")
                cursor.execute(f"ALTER TABLE service_master ADD COLUMN {col} {col_type}")
                if col == "updated_at":
                    cursor.execute("UPDATE service_master SET updated_at = CURRENT_TIMESTAMP")

        # 2. Check fy_financials columns
        cursor.execute("PRAGMA table_info(fy_financials)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if "updated_at" not in columns:
            logger.info("Adding column updated_at to fy_financials...")
            cursor.execute("ALTER TABLE fy_financials ADD COLUMN updated_at DATETIME")
            cursor.execute("UPDATE fy_financials SET updated_at = CURRENT_TIMESTAMP")

        # 3. Create actual_approvals if not exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='actual_approvals'")
        if not cursor.fetchone():
            logger.info("Creating actual_approvals table...")
            cursor.execute("""
                CREATE TABLE actual_approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_id INTEGER NOT NULL,
                    fy VARCHAR NOT NULL,
                    budget_amount REAL,
                    requested_actual REAL,
                    status VARCHAR DEFAULT 'PENDING_APPROVAL',
                    remarks TEXT,
                    requested_by INTEGER,
                    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    approved_by INTEGER,
                    approved_at DATETIME,
                    rejection_remarks TEXT,
                    FOREIGN KEY (service_id) REFERENCES service_master(id),
                    FOREIGN KEY (requested_by) REFERENCES users(id),
                    FOREIGN KEY (approved_by) REFERENCES users(id)
                )
            """)
            cursor.execute("CREATE INDEX idx_actual_approvals_status ON actual_approvals(status)")
            cursor.execute("CREATE INDEX idx_actual_approvals_fy ON actual_approvals(fy)")

        conn.commit()
        logger.info("Migrations completed successfully.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Migration failed: {e}")
        raise e
    finally:
        conn.close()

if __name__ == "__main__":
    run_migrations()
