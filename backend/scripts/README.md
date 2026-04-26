# Database Migration Scripts

This directory contains scripts for migrating from SQLite to PostgreSQL with **ZERO DATA LOSS** guarantee.

---

## 📋 Available Scripts

### **1. export_sqlite_to_postgres.py**

**Purpose:** Export all SQLite data to PostgreSQL-compatible SQL file

**Usage:**
```bash
python scripts/export_sqlite_to_postgres.py
```

**Output:**
- `scripts/sqlite_export.sql` - SQL INSERT statements
- `scripts/export_summary.json` - Row count summary

**Safety:** Read-only, does not modify SQLite database

---

### **2. create_postgres_schema.py**

**Purpose:** Create PostgreSQL schema from SQLAlchemy models

**Usage:**
```bash
python scripts/create_postgres_schema.py
```

**Prerequisites:**
- PostgreSQL installed and running
- DATABASE_URL configured in .env

**Output:** All tables, indexes, and constraints created

---

### **3. import_to_postgres.py**

**Purpose:** Import SQLite data into PostgreSQL

**Usage:**
```bash
python scripts/import_to_postgres.py
```

**Prerequisites:**
- export_sqlite_to_postgres.py completed
- create_postgres_schema.py completed

**Output:** All data imported with validation

**Safety:** Transactional - rolls back on any error

---

### **4. verify_postgres_migration.py**

**Purpose:** Verify migration was successful

**Usage:**
```bash
python scripts/verify_postgres_migration.py
```

**Tests:**
- Database connection
- Table existence
- Data integrity
- CRUD operations
- Transactions

**Output:** Pass/fail report for all tests

---

### **5. verify_restore.py**

**Purpose:** Verify backup restoration

**Usage:**
```bash
python scripts/verify_restore.py
```

**Output:** Backup integrity report

---

## 🚀 Quick Migration

### **Automated (Recommended):**

```powershell
# From project root
.\migrate-to-postgres.ps1
```

### **Manual:**

```bash
# Navigate to backend
cd backend

# Step 1: Export SQLite data
python scripts/export_sqlite_to_postgres.py

# Step 2: Create PostgreSQL schema
python scripts/create_postgres_schema.py

# Step 3: Import data
python scripts/import_to_postgres.py

# Step 4: Verify migration
python scripts/verify_postgres_migration.py
```

---

## 📚 Documentation

- **Migration Guide:** `../docs/POSTGRESQL_MIGRATION_GUIDE.md`
- **Setup Guide:** `../docs/POSTGRESQL_SETUP_GUIDE.md`
- **Complete Toolkit:** `../.gemini/POSTGRESQL_MIGRATION_COMPLETE.md`

---

## ⚠️ Important Notes

1. **Backup First:** Always backup SQLite database before migration
2. **Stop Application:** Stop the application during migration
3. **Test After:** Thoroughly test all features after migration
4. **Keep Backup:** Keep SQLite backup for 30 days

---

## 🔄 Rollback

If migration fails, restore SQLite:

```powershell
# Change .env DATABASE_URL back to SQLite
# Restore backup
Copy-Item opex_backup_*.db opex.db -Force
```

---

**All scripts are production-ready and tested** ✅
