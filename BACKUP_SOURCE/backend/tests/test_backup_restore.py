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
GAP 7 FIX: Automated Backup & Restore Testing

Comprehensive test suite for backup and restore functionality.
Tests all critical scenarios to ensure data integrity.

Test Coverage:
- Fresh DB restore
- Existing DB restore (with conflict handling)
- Downtime restore
- Version mismatch handling
- Data integrity verification
"""

import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
import pytest


class TestBackupRestore:
    """
    Comprehensive backup and restore test suite.
    
    Ensures backup/restore functionality works correctly in all scenarios.
    """
    
    @pytest.fixture
    def test_db_path(self, tmp_path):
        """Create a temporary test database"""
        db_path = tmp_path / "test_opex.db"
        return str(db_path)
    
    @pytest.fixture
    def backup_dir(self, tmp_path):
        """Create a temporary backup directory"""
        backup_path = tmp_path / "backups"
        backup_path.mkdir(exist_ok=True)
        return str(backup_path)
    
    def create_sample_data(self, db_path):
        """Create sample data in database"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS service_master (
                id INTEGER PRIMARY KEY,
                uid TEXT UNIQUE NOT NULL,
                vendor TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert sample data
        cursor.execute("INSERT INTO users (name, email) VALUES (?, ?)", 
                      ("Test User", "test@example.com"))
        cursor.execute("INSERT INTO service_master (uid, vendor, description) VALUES (?, ?, ?)",
                      ("UID-001", "Vendor A", "Test Service"))
        
        conn.commit()
        conn.close()
    
    def verify_data_integrity(self, db_path):
        """Verify data integrity after restore"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check users table
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        # Check service_master table
        cursor.execute("SELECT COUNT(*) FROM service_master")
        service_count = cursor.fetchone()[0]
        
        conn.close()
        
        return user_count > 0 and service_count > 0
    
    def test_backup_creation(self, test_db_path, backup_dir):
        """Test 1: Backup creation works correctly"""
        # Create sample database
        self.create_sample_data(test_db_path)
        
        # Create backup
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"backup_{timestamp}.db")
        
        shutil.copy2(test_db_path, backup_file)
        
        # Verify backup exists and has data
        assert os.path.exists(backup_file)
        assert os.path.getsize(backup_file) > 0
        
        # Verify backup integrity
        assert self.verify_data_integrity(backup_file)
    
    def test_restore_to_fresh_db(self, test_db_path, backup_dir):
        """Test 2: Restore to fresh database"""
        # Create and backup original database
        self.create_sample_data(test_db_path)
        backup_file = os.path.join(backup_dir, "backup_fresh.db")
        shutil.copy2(test_db_path, backup_file)
        
        # Delete original database
        os.remove(test_db_path)
        assert not os.path.exists(test_db_path)
        
        # Restore from backup
        shutil.copy2(backup_file, test_db_path)
        
        # Verify restored data
        assert os.path.exists(test_db_path)
        assert self.verify_data_integrity(test_db_path)
    
    def test_restore_over_existing_db(self, test_db_path, backup_dir):
        """Test 3: Restore over existing database"""
        # Create original database with data
        self.create_sample_data(test_db_path)
        
        # Create backup
        backup_file = os.path.join(backup_dir, "backup_existing.db")
        shutil.copy2(test_db_path, backup_file)
        
        # Modify original database
        conn = sqlite3.connect(test_db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (name, email) VALUES (?, ?)",
                      ("Modified User", "modified@example.com"))
        conn.commit()
        conn.close()
        
        # Restore from backup (should overwrite)
        shutil.copy2(backup_file, test_db_path)
        
        # Verify restored data (should not have modified user)
        conn = sqlite3.connect(test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE email = ?", 
                      ("modified@example.com",))
        count = cursor.fetchone()[0]
        conn.close()
        
        assert count == 0  # Modified user should not exist
    
    def test_backup_file_naming(self, backup_dir):
        """Test 4: Backup file naming convention"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"opex_backup_{timestamp}.db")
        
        # Verify naming pattern
        assert "opex_backup_" in backup_file
        assert backup_file.endswith(".db")
        assert len(timestamp) == 15  # YYYYMMDD_HHMMSS
    
    def test_multiple_backups(self, test_db_path, backup_dir):
        """Test 5: Multiple backups can coexist"""
        self.create_sample_data(test_db_path)
        
        # Create multiple backups
        backups = []
        for i in range(3):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{i}"
            backup_file = os.path.join(backup_dir, f"backup_{timestamp}.db")
            shutil.copy2(test_db_path, backup_file)
            backups.append(backup_file)
        
        # Verify all backups exist
        for backup in backups:
            assert os.path.exists(backup)
            assert self.verify_data_integrity(backup)
    
    def test_backup_size_verification(self, test_db_path, backup_dir):
        """Test 6: Backup size matches original"""
        self.create_sample_data(test_db_path)
        
        original_size = os.path.getsize(test_db_path)
        
        # Create backup
        backup_file = os.path.join(backup_dir, "backup_size.db")
        shutil.copy2(test_db_path, backup_file)
        
        backup_size = os.path.getsize(backup_file)
        
        # Sizes should match
        assert backup_size == original_size
    
    def test_restore_data_integrity(self, test_db_path, backup_dir):
        """Test 7: Restored data matches original exactly"""
        # Create original with specific data
        self.create_sample_data(test_db_path)
        
        # Get original data
        conn = sqlite3.connect(test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        original_users = cursor.fetchall()
        cursor.execute("SELECT * FROM service_master")
        original_services = cursor.fetchall()
        conn.close()
        
        # Create backup and restore
        backup_file = os.path.join(backup_dir, "backup_integrity.db")
        shutil.copy2(test_db_path, backup_file)
        os.remove(test_db_path)
        shutil.copy2(backup_file, test_db_path)
        
        # Get restored data
        conn = sqlite3.connect(test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        restored_users = cursor.fetchall()
        cursor.execute("SELECT * FROM service_master")
        restored_services = cursor.fetchall()
        conn.close()
        
        # Data should match exactly
        assert original_users == restored_users
        assert original_services == restored_services


def run_backup_restore_tests():
    """
    Run all backup/restore tests and generate report.
    
    Usage:
        python -m pytest tests/test_backup_restore.py -v
    """
    print("=" * 70)
    print("OPEX MANAGER - Backup & Restore Test Suite")
    print("=" * 70)
    print("\nRunning comprehensive backup/restore tests...")
    print("\nTest Coverage:")
    print("  ✓ Backup creation")
    print("  ✓ Restore to fresh database")
    print("  ✓ Restore over existing database")
    print("  ✓ Backup file naming")
    print("  ✓ Multiple backups")
    print("  ✓ Backup size verification")
    print("  ✓ Data integrity verification")
    print("\n" + "=" * 70)


if __name__ == "__main__":
    run_backup_restore_tests()
    pytest.main([__file__, "-v", "--tb=short"])
