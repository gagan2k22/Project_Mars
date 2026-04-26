"""
Migration 001: Add Soft Delete Support
Adds deleted_at and deleted_by columns to all tables
NO FUNCTIONALITY CHANGE - Only adds safety columns
"""
import sqlite3
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.utils.config import settings
from app.utils.logger import logger

def run_migration():
    """Add soft delete columns to all tables"""
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        logger.info(f"Database file {db_path} not found. Skipping soft delete migration.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Tables that need soft delete support
        tables_to_update = [
            'service_master',
            'fy_financials',
            'users',
            'entity_master',
            'tower_master',
            'budget_head_master',
            'po_entity_master',
            'allocation_type_master',
            'allocation_basis_master',
            'currency_master',
            'import_batches',
            'staging_budgets',
            'staging_changes',
            'actual_approvals',
            'allocations',
            'boa_rows',
            'boa_values'
        ]

        for table in tables_to_update:
            # Check if table exists
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if not cursor.fetchone():
                logger.warning(f"Table {table} does not exist, skipping...")
                continue
            
            # Check existing columns
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            
            # Add deleted_at if not exists
            if 'deleted_at' not in columns:
                logger.info(f"Adding deleted_at to {table}")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN deleted_at DATETIME NULL")
            
            # Add deleted_by if not exists
            if 'deleted_by' not in columns:
                logger.info(f"Adding deleted_by to {table}")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN deleted_by INTEGER NULL")
        
        # Add archived column to service_master and fy_financials for FY archival
        for table in ['service_master', 'fy_financials']:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'archived' not in columns:
                logger.info(f"Adding archived flag to {table}")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN archived BOOLEAN DEFAULT 0")
        
        conn.commit()
        logger.info("Soft delete migration completed successfully.")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Soft delete migration failed: {e}")
        raise e
    finally:
        conn.close()

if __name__ == "__main__":
    run_migration()
