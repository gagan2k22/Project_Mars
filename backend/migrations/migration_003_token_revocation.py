"""
Database migration script to add token revocation support.
Creates revoked_tokens table.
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
    logger.info("Starting database migration for token revocation...")
    
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            # Create revoked_tokens table
            logger.info("Creating revoked_tokens table...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS revoked_tokens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    token VARCHAR(500) UNIQUE NOT NULL,
                    revoked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME NOT NULL
                );
            """))
            logger.info("   Revoked tokens table created.")
            
            # Create index
            logger.info("Creating indexes...")
            try:
                conn.execute(text("CREATE INDEX idx_revoked_token ON revoked_tokens(token);"))
                logger.info("   Created index idx_revoked_token")
            except Exception as e:
                if "already exists" in str(e).lower():
                    logger.info("   Index already exists, skipping.")
                else:
                    logger.warning(f"   Error creating index: {e}")
                    
            try:
                conn.execute(text("CREATE INDEX idx_token_expiry ON revoked_tokens(expires_at);"))
                logger.info("   Created index idx_token_expiry")
            except Exception as e:
                if "already exists" in str(e).lower():
                    logger.info("   Index already exists, skipping.")
                else:
                    logger.warning(f"   Error creating index: {e}")

            trans.commit()
            logger.info("Migration completed successfully!")
            
        except Exception as e:
            trans.rollback()
            logger.error(f"Migration failed: {e}")
            sys.exit(1)

if __name__ == "__main__":
    run_migration()
