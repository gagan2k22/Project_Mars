# 🔄 Migration Guide

**Version**: 3.0.0  
**Author**: Gagan Sharma  
**Last Updated**: 2026-01-03

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Migration Procedures](#migration-procedures)
3. [Migration Lifecycle](#migration-lifecycle)
4. [Rollback Procedures](#rollback-procedures)
5. [Fresh Environment Setup](#fresh-environment-setup)
6. [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

This guide covers all database migration procedures for OPEX Manager, including:
- Running migrations
- Migration lifecycle tracking
- Rollback procedures
- Fresh environment setup

---

## 🚀 Migration Procedures

### Automatic Migration (Recommended)

Migrations run automatically when you start the application:

```powershell
# Migrations run automatically
start.bat
```

The `migrate.py` script runs before the application starts.

### Manual Migration

If you need to run migrations manually:

```powershell
cd backend
python migrate.py
```

**Expected Output**:
```
>> Running migrations...
>> Migration: 001_add_soft_deletes.py
>> ✓ Soft delete columns added
>> All migrations complete
```

---

## 📊 Migration Lifecycle

### Active Migrations

#### `migration_001_add_soft_deletes.py`
- **Status**: 🚀 ACTIVE
- **Purpose**: Adds soft delete functionality to core tables
- **Tables Modified**:
  - `service_master` - Added `is_deleted`, `deleted_at`, `deleted_by`
  - `fy_financials` - Added `is_deleted`, `deleted_at`, `deleted_by`
  - `users` - Added `is_deleted`, `deleted_at`, `deleted_by`
- **Idempotent**: ✅ Yes - Safe to run multiple times
- **Dependencies**: None

### Executed & Deprecated

#### `001_add_soft_deletes.py` (Original)
- **Status**: ✅ EXECUTED & DELETED
- **Execution Date**: 2025-12-31
- **Reason for Deletion**: Successfully applied to all environments. Schema changes now part of `create_tables.py`.
- **Safety**: ✅ Safe - All production databases have this migration applied
- **Rollback**: Not required - Schema is permanent

---

## 🛡️ Migration Safety Guidelines

### ✅ SAFE TO DELETE A MIGRATION IF:
1. Migration has been executed in **all environments** (dev, staging, production)
2. Schema changes are now part of `create_tables.py` or `migrate.py`
3. No fresh environment deployments depend on it
4. CI/CD pipelines have been updated
5. Migration is documented as "EXECUTED & DEPRECATED"

### ⚠️ NEVER DELETE A MIGRATION IF:
1. Any environment (including developer machines) might need it
2. CI/CD pipelines reference it
3. Fresh database initialization depends on it
4. Not documented in this lifecycle file

---

## 🔧 Migration Execution Process

### Step-by-Step

1. **Backup Database** (Production only):
   ```powershell
   cd backend
   python -c "import shutil; shutil.copy('opex.db', 'opex.db.backup')"
   ```

2. **Run Migration**:
   ```powershell
   python migrate.py
   ```

3. **Verify Migration**:
   ```powershell
   python scripts/check_database_health.py
   ```

4. **Test Application**:
   - Start application
   - Test critical features
   - Verify data integrity

---

## 🔄 Rollback Procedures

### If a Migration Fails

1. **Check Logs**:
   ```powershell
   # Review migration logs
   type backend\logs\app.log
   ```

2. **Verify Database State**:
   ```powershell
   python scripts/check_database_health.py
   ```

3. **Manual Rollback** (if needed):
   ```sql
   -- Example: Remove soft delete columns
   ALTER TABLE service_master DROP COLUMN is_deleted;
   ALTER TABLE service_master DROP COLUMN deleted_at;
   ALTER TABLE service_master DROP COLUMN deleted_by;
   ```

4. **Restore from Backup** (Production):
   ```powershell
   # Stop application
   # Restore backup
   copy opex.db.backup opex.db
   # Restart application
   ```

---

## 🆕 Fresh Environment Setup

For fresh database initialization:

### Step 1: Create Tables
```powershell
cd backend
python create_tables.py
```

### Step 2: Run Migrations
```powershell
python migrate.py
```

### Step 3: Seed Data
```powershell
python seed.py
```

### Verification
```powershell
python scripts/check_database_health.py
```

**Expected Output**:
```
✓ All tables exist
✓ All columns present
✓ Indexes created
✓ Default users exist
✓ Master data loaded
```

---

## 📝 Adding New Migrations

When adding a new migration:

1. **Create Migration File**:
   ```powershell
   # In backend/migrations/
   # Name: migration_XXX_description.py
   ```

2. **Make it Idempotent**:
   ```python
   # Check if migration already applied
   if column_exists('table_name', 'column_name'):
       print("Migration already applied")
       return
   
   # Apply migration
   add_column('table_name', 'column_name', 'type')
   ```

3. **Update Documentation**:
   - Add to this file
   - Update migration tracking table
   - Document rollback procedure

4. **Test in Dev**:
   - Test on fresh database
   - Test on existing database
   - Test rollback procedure

5. **Deploy**:
   - Deploy to staging
   - Verify
   - Deploy to production

---

## 🐛 Troubleshooting

### Issue: Migration fails with "Table already exists"

**Solution**:
- Migration is not idempotent
- Add check before creating table:
  ```python
  if not table_exists('table_name'):
      create_table('table_name')
  ```

### Issue: Migration fails with "Column already exists"

**Solution**:
- Migration already partially applied
- Add check before adding column:
  ```python
  if not column_exists('table_name', 'column_name'):
      add_column('table_name', 'column_name', 'type')
  ```

### Issue: Migration fails with "Foreign key constraint"

**Solution**:
- Drop foreign key constraints before migration
- Re-add after migration completes

### Issue: Data loss during migration

**Solution**:
- Always backup before migration
- Test migration on copy of production data
- Have rollback plan ready

---

## 📊 Migration Tracking Table

| Migration File | Status | Executed Date | Environments | Can Delete? |
|---------------|--------|---------------|--------------|-------------|
| `001_add_soft_deletes.py` (original) | DEPRECATED | 2025-12-31 | ALL | ✅ YES (deleted) |
| `migration_001_add_soft_deletes.py` | ACTIVE | 2025-12-31 | ALL | ❌ NO |

---

## 🔍 Verification Commands

### Check if Migration Applied
```powershell
# Check if soft delete columns exist
python -c "from app.database import engine; from sqlalchemy import inspect; inspector = inspect(engine); print('is_deleted' in [c['name'] for c in inspector.get_columns('service_master')])"
```

### List All Tables
```powershell
python -c "from app.database import engine; from sqlalchemy import inspect; print(inspect(engine).get_table_names())"
```

### Check Table Schema
```powershell
python -c "from app.database import engine; from sqlalchemy import inspect; inspector = inspect(engine); print(inspector.get_columns('service_master'))"
```

---

## 📞 Support

For migration issues:
- Check `backend/logs/app.log`
- Run `python scripts/check_database_health.py`
- Review this guide
- Contact: Gagan Sharma

---

## 🎯 Best Practices

1. **Always Backup** before running migrations in production
2. **Test Migrations** in dev/staging first
3. **Make Migrations Idempotent** - safe to run multiple times
4. **Document Everything** - update this file for every migration
5. **Have Rollback Plan** - know how to undo changes
6. **Monitor After Migration** - watch logs and metrics
7. **Communicate** - notify team before production migrations

---

**System Signature**: `OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026`
