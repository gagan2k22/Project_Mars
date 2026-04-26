"""
Database migration script to add approval workflow enhancements.
Adds snapshot fields to actual_approvals, creates notifications and fy_archives tables.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.utils.config import settings
from app.utils.logger import logger

# Database connection
SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL
engine = create_engine(SQLALCHEMY_DATABASE_URL)

def run_migration():
    logger.info("Starting database migration for approval enhancements...")
    
    with engine.connect() as conn:
        # Start transaction
        trans = conn.begin()
        try:
            # 1. Add columns to actual_approvals
            logger.info("Updating actual_approvals table...")
            
            # Use separate statements for each column to handle cases where some might already exist
            cols_to_add = [
                ("budget_at_request", "FLOAT"),
                ("actual_at_request", "FLOAT"),
                ("variance_at_request", "FLOAT"),
                ("override_type", "VARCHAR(50)"),
                ("override_remarks", "TEXT"),
                ("parent_request_id", "INTEGER REFERENCES actual_approvals(id)")
            ]
            
            for col_name, col_type in cols_to_add:
                try:
                    conn.execute(text(f"ALTER TABLE actual_approvals ADD COLUMN {col_name} {col_type};"))
                    logger.info(f"   Added {col_name}")
                except Exception as e:
                    if "already exists" in str(e).lower():
                        logger.info(f"   Column {col_name} already exists, skipping.")
                    else:
                        logger.warning(f"   Error adding {col_name}: {e}")
            
            # 2. Create notifications table
            logger.info("Creating notifications table...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER REFERENCES users(id),
                    type VARCHAR(50) NOT NULL,
                    severity VARCHAR(20) DEFAULT 'INFO',
                    title VARCHAR(255) NOT NULL,
                    message TEXT NOT NULL,
                    reference_id INTEGER,
                    reference_type VARCHAR(50),
                    is_read BOOLEAN DEFAULT FALSE,
                    is_dismissed BOOLEAN DEFAULT FALSE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME,
                    dedup_key VARCHAR(255),
                    UNIQUE (user_id, dedup_key)
                );
            """))
            logger.info("   Notifications table created.")
            
            # 3. Create fy_archives table
            logger.info("Creating fy_archives table...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS fy_archives (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fy VARCHAR(10) UNIQUE NOT NULL,
                    archived_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    archived_by INTEGER REFERENCES users(id),
                    is_locked BOOLEAN DEFAULT 1,
                    remarks TEXT,
                    unlocked_at DATETIME,
                    unlocked_by INTEGER REFERENCES users(id),
                    unlock_reason TEXT
                );
            """))
            logger.info("   FY archives table created.")
            
            # 4. Create indexes
            logger.info("Creating indexes...")
            indexes = [
                ("idx_parent_request", "actual_approvals(parent_request_id)"),
                ("idx_override_type", "actual_approvals(override_type)"),
                ("idx_user_unread", "notifications(user_id, is_read)"),
                ("idx_dedup", "notifications(user_id, dedup_key)"),
                ("idx_fy_locked", "fy_archives(fy, is_locked)")
            ]
            
            for idx_name, idx_target in indexes:
                try:
                    conn.execute(text(f"CREATE INDEX {idx_name} ON {idx_target};"))
                    logger.info(f"   Created index {idx_name}")
                except Exception as e:
                    if "already exists" in str(e).lower():
                        logger.info(f"   Index {idx_name} already exists, skipping.")
                    else:
                        logger.warning(f"   Error creating index {idx_name}: {e}")
            
            trans.commit()
            logger.info("Migration completed successfully!")
            
        except Exception as e:
            trans.rollback()
            logger.error(f"Migration failed: {e}")
            sys.exit(1)

if __name__ == "__main__":
    run_migration()
