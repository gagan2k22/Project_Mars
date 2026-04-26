"""
Verify PostgreSQL migration was successful
Tests all critical functionality
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine, SessionLocal
from app.models.schemas import User, ServiceMaster, FYFinancials
from app.utils.logger import logger
from sqlalchemy import inspect, text

def verify_migration():
    """Comprehensive migration verification"""
    
    logger.info("🔍 Starting migration verification...")
    
    db = SessionLocal()
    
    try:
        # Test 1: Database connection
        logger.info("\n1️⃣ Testing database connection...")
        result = db.execute(text("SELECT 1")).scalar()
        assert result == 1
        logger.info("   ✅ Connection successful")
        
        # Test 2: Verify all tables exist
        logger.info("\n2️⃣ Verifying tables...")
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        required_tables = [
            'users', 'service_master', 'fy_financials', 
            'actual_approvals', 'notifications', 'audit_logs',
            'activity_logs', 'import_logs', 'remarks_history'
        ]
        
        missing_tables = []
        for table in required_tables:
            if table in tables:
                logger.info(f"   ✅ {table}")
            else:
                logger.error(f"   ❌ {table} MISSING!")
                missing_tables.append(table)
        
        if missing_tables:
            logger.error(f"\n❌ Missing tables: {missing_tables}")
            return False
        
        # Test 3: Verify data
        logger.info("\n3️⃣ Verifying data...")
        
        user_count = db.query(User).count()
        logger.info(f"   Users: {user_count}")
        
        service_count = db.query(ServiceMaster).count()
        logger.info(f"   Services: {service_count}")
        
        financial_count = db.query(FYFinancials).count()
        logger.info(f"   Financials: {financial_count}")
        
        if user_count == 0:
            logger.warning("   ⚠️ No users found - this might be a fresh install")
        
        # Test 4: Test queries
        logger.info("\n4️⃣ Testing queries...")
        
        # Test user query
        users = db.query(User).limit(5).all()
        logger.info(f"   ✅ User query: {len(users)} users")
        
        # Test service query
        services = db.query(ServiceMaster).limit(5).all()
        logger.info(f"   ✅ Service query: {len(services)} services")
        
        # Test join query if data exists
        if service_count > 0 and financial_count > 0:
            results = db.query(ServiceMaster).join(FYFinancials).limit(5).all()
            logger.info(f"   ✅ Join query: {len(results)} results")
        
        # Test 5: Test write operations
        logger.info("\n5️⃣ Testing write operations...")
        
        # Create test user
        from datetime import datetime
        test_user = User(
            email=f"test_{datetime.now().timestamp()}@test.com",
            name="Migration Test User",
            hashed_password="test",
            is_active=True
        )
        db.add(test_user)
        db.commit()
        logger.info("   ✅ Insert successful")
        
        # Update test user
        test_user.name = "Updated Test User"
        db.commit()
        logger.info("   ✅ Update successful")
        
        # Delete test user
        db.delete(test_user)
        db.commit()
        logger.info("   ✅ Delete successful")
        
        # Test 6: Test transactions
        logger.info("\n6️⃣ Testing transactions...")
        try:
            # Start transaction
            test_user2 = User(
                email=f"test2_{datetime.now().timestamp()}@test.com",
                name="Test User 2",
                hashed_password="test",
                is_active=True
            )
            db.add(test_user2)
            db.flush()
            
            # Rollback
            db.rollback()
            logger.info("   ✅ Rollback successful")
        except Exception as e:
            logger.error(f"   ❌ Transaction test failed: {e}")
            return False
        
        logger.info("\n" + "="*60)
        logger.info("✅ ALL TESTS PASSED!")
        logger.info("🎉 PostgreSQL migration verified successfully!")
        logger.info("="*60)
        
        return True
        
    except Exception as e:
        logger.error(f"\n❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        db.close()

if __name__ == "__main__":
    success = verify_migration()
    sys.exit(0 if success else 1)
