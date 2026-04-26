"""
Create PostgreSQL schema from SQLAlchemy models
Ensures all tables, indexes, and constraints are created
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import Base, engine
from app.models import schemas  # Import all models
from app.utils.logger import logger

def create_schema():
    """Create all tables in PostgreSQL"""
    
    logger.info("🔄 Creating PostgreSQL schema...")
    
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("✅ Schema created successfully!")
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logger.info(f"📊 Created {len(tables)} tables:")
        for table in sorted(tables):
            logger.info(f"   ✅ {table}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Schema creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_schema()
    sys.exit(0 if success else 1)
