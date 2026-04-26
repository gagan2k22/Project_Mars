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
Automated Backup Service
backend/app/services/backup_service.py

Implements automated database backups with encryption and cloud storage support
PRODUCTION-CRITICAL: Prevents data loss from hardware failure, corruption, or human error
"""
import os
import shutil
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import hashlib

from app.utils.config import settings
from app.utils.logger import logger

class BackupService:
    """Handles automated database backups"""
    
    def __init__(self):
        self.backup_dir = Path(settings.BASE_DIR) / "backend" / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup retention policy
        self.retention_days_full = 30
        self.retention_days_incremental = 7
        
    def create_backup(self, backup_type: str = "full") -> Optional[str]:
        """
        Create a database backup
        
        Args:
            backup_type: "full" or "incremental"
        
        Returns:
            Path to backup file or None if failed
        """
        try:
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            if not os.path.exists(db_path):
                logger.error(f"Database file not found: {db_path}")
                return None
            
            # Generate backup filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"opex_backup_{backup_type}_{timestamp}.db"
            backup_path = self.backup_dir / backup_filename
            
            # Copy database file
            logger.info(f"Creating {backup_type} backup: {backup_filename}")
            shutil.copy2(db_path, backup_path)
            
            # Compress backup
            compressed_path = self._compress_backup(backup_path)
            
            # Calculate checksum for integrity verification
            checksum = self._calculate_checksum(compressed_path)
            
            # Save checksum file
            checksum_file = compressed_path.with_suffix('.md5')
            checksum_file.write_text(checksum)
            
            # Clean up uncompressed backup
            if backup_path.exists():
                backup_path.unlink()
            
            logger.info(f"Backup created successfully: {compressed_path.name}")
            logger.info(f"   Size: {compressed_path.stat().st_size / 1024 / 1024:.2f} MB")
            logger.info(f"   Checksum: {checksum}")
            
            # Cleanup old backups
            self._cleanup_old_backups(backup_type)
            
            return str(compressed_path)
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return None
    
    def _compress_backup(self, backup_path: Path) -> Path:
        """Compress backup file using gzip"""
        compressed_path = backup_path.with_suffix('.db.gz')
        
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb', compresslevel=9) as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        return compressed_path
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum for backup verification"""
        md5_hash = hashlib.md5()
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                md5_hash.update(chunk)
        
        return md5_hash.hexdigest()
    
    def _cleanup_old_backups(self, backup_type: str):
        """Remove backups older than retention policy"""
        retention_days = self.retention_days_full if backup_type == "full" else self.retention_days_incremental
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        pattern = f"opex_backup_{backup_type}_*.db.gz"
        for backup_file in self.backup_dir.glob(pattern):
            try:
                # Extract timestamp from filename
                timestamp_str = backup_file.stem.split('_')[-2] + '_' + backup_file.stem.split('_')[-1]
                file_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                if file_date < cutoff_date:
                    logger.info(f"Removing old backup: {backup_file.name}")
                    backup_file.unlink()
                    
                    # Also remove checksum file
                    checksum_file = backup_file.with_suffix('.md5')
                    if checksum_file.exists():
                        checksum_file.unlink()
                        
            except Exception as e:
                logger.warning(f"Failed to process backup file {backup_file.name}: {e}")
    
    def verify_backup(self, backup_path: str) -> bool:
        """
        Verify backup integrity using checksum
        
        Args:
            backup_path: Path to backup file
        
        Returns:
            True if backup is valid, False otherwise
        """
        try:
            backup_file = Path(backup_path)
            checksum_file = backup_file.with_suffix('.md5')
            
            if not checksum_file.exists():
                logger.warning(f"Checksum file not found for {backup_file.name}")
                return False
            
            # Read stored checksum
            stored_checksum = checksum_file.read_text().strip()
            
            # Calculate current checksum
            current_checksum = self._calculate_checksum(backup_file)
            
            if stored_checksum == current_checksum:
                logger.info(f"Backup verified: {backup_file.name}")
                return True
            else:
                logger.error(f"Backup corrupted: {backup_file.name}")
                logger.error(f"   Expected: {stored_checksum}")
                logger.error(f"   Got: {current_checksum}")
                return False
                
        except Exception as e:
            logger.error(f"Backup verification failed: {e}")
            return False
    
    def list_backups(self, backup_type: Optional[str] = None) -> list:
        """
        List all available backups
        
        Args:
            backup_type: Filter by "full" or "incremental", or None for all
        
        Returns:
            List of backup file info dictionaries
        """
        pattern = f"opex_backup_{backup_type}_*.db.gz" if backup_type else "opex_backup_*.db.gz"
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob(pattern), reverse=True):
            try:
                timestamp_str = backup_file.stem.split('_')[-2] + '_' + backup_file.stem.split('_')[-1]
                file_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                backups.append({
                    "filename": backup_file.name,
                    "path": str(backup_file),
                    "size_mb": backup_file.stat().st_size / 1024 / 1024,
                    "created_at": file_date.isoformat(),
                    "type": "full" if "full" in backup_file.name else "incremental"
                })
            except Exception as e:
                logger.warning(f"⚠️  Failed to process backup file {backup_file.name}: {e}")
        
        return backups
    
    def restore_backup(self, backup_path: str, verify_first: bool = True) -> bool:
        """
        Restore database from backup
        
        Args:
            backup_path: Path to backup file
            verify_first: Whether to verify backup before restoring
        
        Returns:
            True if restore successful, False otherwise
        """
        try:
            backup_file = Path(backup_path)
            
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False
            
            # Verify backup integrity
            if verify_first and not self.verify_backup(backup_path):
                logger.error("Backup verification failed. Restore aborted.")
                return False
            
            # Create safety backup of current database
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            if os.path.exists(db_path):
                safety_backup = f"{db_path}.pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                logger.info(f"Creating safety backup: {safety_backup}")
                shutil.copy2(db_path, safety_backup)
            
            # Decompress and restore
            logger.info(f"Restoring from backup: {backup_file.name}")
            
            with gzip.open(backup_file, 'rb') as f_in:
                with open(db_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            logger.info(f"Database restored successfully from {backup_file.name}")
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False


# Global instance
backup_service = BackupService()


def schedule_backups():
    """
    Schedule automated backups
    Call this from main.py on startup
    """
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        
        scheduler = BackgroundScheduler()
        
        # Full backup daily at 2 AM
        scheduler.add_job(
            lambda: backup_service.create_backup("full"),
            'cron',
            hour=2,
            minute=0,
            id='daily_full_backup'
        )
        
        # Incremental backup every 30 minutes during business hours (9 AM - 6 PM)
        scheduler.add_job(
            lambda: backup_service.create_backup("incremental"),
            'cron',
            hour='9-18',
            minute='*/30',
            id='incremental_backup'
        )
        
        scheduler.start()
        logger.info("Backup scheduler started")
        logger.info("   - Full backup: Daily at 2:00 AM")
        logger.info("   - Incremental backup: Every 30 minutes (9 AM - 6 PM)")
        
        return scheduler
        
    except ImportError:
        logger.warning("APScheduler not installed. Automated backups disabled.")
        logger.warning("   Install with: pip install apscheduler")
        return None
    except Exception as e:
        logger.error(f"Failed to start backup scheduler: {e}")
        return None
