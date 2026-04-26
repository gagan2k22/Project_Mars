
import sys
import os
from sqlalchemy import text
from app.database import engine
from app.utils.config import settings

def fix_net_budget_allocations():
    print(f"Connecting to database: {settings.DATABASE_URL}")
    
    with engine.connect() as conn:
        print("Checking 'net_budget_allocations' schema...")
        
        # Check if columns exist
        missing_cols = []
        try:
            # Try to select the columns - if fail, they are missing
            conn.execute(text("SELECT allocation_reason, basis_name FROM net_budget_allocations LIMIT 1"))
            print("Columns already exist via SELECT check.")
        except Exception:
            conn.rollback() # Reset transaction after failed SELECT
            missing_cols = ["allocation_reason", "basis_name"]
            print("Columns missing (SELECT failed). Transaction rolled back.")

        if not missing_cols:
            print("Schema is up to date.")
            return

        print(f"Adding missing columns: {missing_cols}")
        
        if "sqlite" in settings.DATABASE_URL:
            # SQLite handles transactions differently or autocommits DDL
            if "allocation_reason" in missing_cols:
                print("Adding allocation_reason (SQLite)...")
                conn.execute(text("ALTER TABLE net_budget_allocations ADD COLUMN allocation_reason TEXT"))
            if "basis_name" in missing_cols:
                print("Adding basis_name (SQLite)...")
                conn.execute(text("ALTER TABLE net_budget_allocations ADD COLUMN basis_name TEXT"))
        else:
            # PostgreSQL
            # For SQLAlchemy 1.4/2.0 consistency, enable COMMIT
            if "allocation_reason" in missing_cols:
                print("Adding allocation_reason (PostgreSQL)...")
                conn.execute(text("ALTER TABLE net_budget_allocations ADD COLUMN allocation_reason TEXT"))
            if "basis_name" in missing_cols:
                print("Adding basis_name (PostgreSQL)...")
                conn.execute(text("ALTER TABLE net_budget_allocations ADD COLUMN basis_name VARCHAR"))
        
        conn.commit()
        print("Schema successfully patched!")

if __name__ == "__main__":
    try:
        fix_net_budget_allocations()
    except Exception as e:
        print(f"Error fixing schema: {e}")
