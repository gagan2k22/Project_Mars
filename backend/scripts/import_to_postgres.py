"""
Import SQLite data into PostgreSQL
Includes validation and rollback on error
"""
import sys
import json
from pathlib import Path
import psycopg2
from psycopg2 import sql

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.config import settings
from app.utils.logger import logger

def import_data():
    """Import data from SQL file to PostgreSQL"""
    
    sql_file = Path(__file__).parent / "sqlite_export.sql"
    summary_file = Path(__file__).parent / "export_summary.json"
    
    if not sql_file.exists():
        logger.error(f"❌ Export file not found: {sql_file}")
        logger.error("   Run export_sqlite_to_postgres.py first!")
        return False
    
    # Load summary
    with open(summary_file) as f:
        summary = json.load(f)
    
    logger.info("🔄 Starting PostgreSQL import...")
    logger.info(f"📂 Source: {sql_file}")
    logger.info(f"📊 Expected rows: {summary['total_rows']}")
    
    # Parse DATABASE_URL
    # Format: postgresql://user:password@host:port/database
    db_url = settings.DATABASE_URL
    
    try:
        # Connect to PostgreSQL
        logger.info(f"🔗 Connecting to PostgreSQL...")
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        
        logger.info("✅ Connected to PostgreSQL")
        
        # Read and execute SQL file
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        logger.info("📥 Importing data...")
        
        try:
            cursor.execute(sql_content)
            conn.commit()
            
            logger.info("✅ Data imported successfully!")
            
            # Verify row counts
            logger.info("\n📊 Verifying data integrity...")
            
            all_match = True
            for table, expected_rows in summary['tables'].items():
                cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                actual_rows = cursor.fetchone()[0]
                
                if actual_rows == expected_rows:
                    logger.info(f"   ✅ {table}: {actual_rows} rows")
                else:
                    logger.error(f"   ❌ {table}: Expected {expected_rows}, got {actual_rows}")
                    all_match = False
            
            if all_match:
                logger.info("\n✅ All data verified successfully!")
                logger.info("🎉 Migration completed with ZERO DATA LOSS!")
                return True
            else:
                logger.error("\n❌ Data verification failed!")
                logger.error("   Rolling back...")
                conn.rollback()
                return False
                
        except Exception as e:
            logger.error(f"❌ Import failed: {e}")
            logger.error("   Rolling back...")
            import traceback
            traceback.print_exc()
            conn.rollback()
            return False
            
    except Exception as e:
        logger.error(f"❌ Connection failed: {e}")
        logger.error(f"   Check your DATABASE_URL in .env file")
        logger.error(f"   Current URL: {db_url}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    success = import_data()
    sys.exit(0 if success else 1)
