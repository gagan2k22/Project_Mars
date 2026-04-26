# 🚀 PostgreSQL Setup & Configuration Guide

## Quick Start (TL;DR)

```powershell
# 1. Install PostgreSQL
# Download from: https://www.postgresql.org/download/windows/

# 2. Create database and user
psql -U postgres
CREATE DATABASE opex_db;
CREATE USER opex_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE opex_db TO opex_user;
\c opex_db
GRANT ALL ON SCHEMA public TO opex_user;
\q

# 3. Configure application
Copy-Item backend\.env.postgres.template backend\.env
# Edit backend\.env with your password

# 4. Run migration
.\migrate-to-postgres.ps1

# 5. Start application
npm run dev
```

---

## 📋 Detailed Setup Instructions

### Step 1: Install PostgreSQL

#### **Windows:**

1. **Download Installer:**
   - Visit: https://www.postgresql.org/download/windows/
   - Download PostgreSQL 16.x (latest stable)
   - File size: ~300 MB

2. **Run Installation:**
   ```
   Double-click the installer
   
   Installation Settings:
   ✅ Installation Directory: C:\Program Files\PostgreSQL\16
   ✅ Components:
      - PostgreSQL Server (required)
      - pgAdmin 4 (recommended)
      - Command Line Tools (required)
      - Stack Builder (optional)
   ✅ Data Directory: C:\Program Files\PostgreSQL\16\data
   ✅ Password: [CREATE A STRONG PASSWORD]
   ✅ Port: 5432
   ✅ Locale: [Default]
   ```

3. **Verify Installation:**
   ```powershell
   # Open PowerShell
   psql --version
   # Output: psql (PostgreSQL) 16.x
   ```

4. **Add to PATH (if not automatic):**
   ```powershell
   # Add to System Environment Variables:
   C:\Program Files\PostgreSQL\16\bin
   ```

#### **Linux (Ubuntu/Debian):**

```bash
# Update package list
sudo apt update

# Install PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# Start service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Verify
psql --version
```

---

### Step 2: Create Database and User

#### **Windows:**

```powershell
# Open PowerShell as Administrator

# Connect to PostgreSQL
psql -U postgres

# You'll be prompted for the password you set during installation
```

#### **Linux:**

```bash
# Switch to postgres user
sudo -u postgres psql
```

#### **Run These SQL Commands:**

```sql
-- Create database
CREATE DATABASE opex_db;

-- Create user with strong password
CREATE USER opex_user WITH PASSWORD 'YourSecurePassword123!';

-- Grant privileges on database
GRANT ALL PRIVILEGES ON DATABASE opex_db TO opex_user;

-- Connect to the database
\c opex_db

-- Grant schema privileges (PostgreSQL 15+)
GRANT ALL ON SCHEMA public TO opex_user;

-- Grant default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;

-- Verify user was created
\du

-- Verify database was created
\l

-- Exit
\q
```

#### **Test Connection:**

```powershell
# Test with new user
psql -U opex_user -d opex_db -h localhost

# If successful, you'll see:
# opex_db=>

# Exit
\q
```

---

### Step 3: Install Python PostgreSQL Driver

```powershell
# Navigate to backend directory
cd backend

# Install psycopg2-binary
pip install psycopg2-binary

# Verify installation
python -c "import psycopg2; print('PostgreSQL driver installed:', psycopg2.__version__)"
```

**Add to requirements.txt:**

```txt
psycopg2-binary==2.9.9
```

---

### Step 4: Configure Application

#### **Create .env file:**

```powershell
# Copy template
Copy-Item backend\.env.postgres.template backend\.env

# Edit the file
notepad backend\.env
```

#### **Update these values:**

```env
# PostgreSQL Connection
DATABASE_URL=postgresql://opex_user:YourSecurePassword123!@localhost:5432/opex_db

# JWT Secret (generate new one)
JWT_SECRET=your-random-secret-key-here

# Environment
NODE_ENV=production
```

#### **Generate Secure JWT Secret:**

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Copy the output to JWT_SECRET in .env
```

---

### Step 5: Run Migration

#### **Automated Migration (Recommended):**

```powershell
# Run the migration script
.\migrate-to-postgres.ps1
```

This script will:
1. ✅ Check PostgreSQL installation
2. ✅ Verify Python driver
3. ✅ Backup SQLite database
4. ✅ Export SQLite data
5. ✅ Create PostgreSQL schema
6. ✅ Import data
7. ✅ Verify migration
8. ✅ Report results

#### **Manual Migration (Step-by-Step):**

```powershell
# 1. Backup SQLite
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
Copy-Item backend\opex.db backend\opex_backup_$timestamp.db

# 2. Export SQLite data
python backend\scripts\export_sqlite_to_postgres.py

# 3. Create PostgreSQL schema
python backend\scripts\create_postgres_schema.py

# 4. Import data
python backend\scripts\import_to_postgres.py

# 5. Verify migration
python backend\scripts\verify_postgres_migration.py
```

---

### Step 6: Start Application

```powershell
# Start the application
npm run dev
```

**Expected Output:**

```
[0] INFO:     Uvicorn running on http://0.0.0.0:3000
[0] INFO:     Application startup complete.
[1] VITE v7.3.0  ready in 2298 ms
[1] ➜  Local:   http://localhost:5173/
```

---

### Step 7: Verify Everything Works

#### **Test Checklist:**

- [ ] Application starts without errors
- [ ] Can login with existing users
- [ ] Can view budget tracker
- [ ] Can create new budget entry
- [ ] Can update existing entry
- [ ] Can delete entry
- [ ] Can import Excel file
- [ ] Can export to Excel
- [ ] All reports work
- [ ] Notifications work

#### **Check Database:**

```powershell
# Connect to PostgreSQL
psql -U opex_user -d opex_db -h localhost

# Check table counts
SELECT 
    schemaname,
    tablename,
    (SELECT COUNT(*) FROM pg_class WHERE relname = tablename) as row_count
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

# Exit
\q
```

---

## 🔧 PostgreSQL Configuration (Optional)

### **Performance Tuning:**

Edit `postgresql.conf` (usually in `C:\Program Files\PostgreSQL\16\data\`):

```conf
# Memory Settings
shared_buffers = 256MB          # 25% of RAM
effective_cache_size = 1GB      # 50-75% of RAM
work_mem = 16MB                 # Per operation
maintenance_work_mem = 128MB    # For maintenance

# Connection Settings
max_connections = 100           # Adjust based on needs

# Write-Ahead Log
wal_buffers = 16MB
checkpoint_completion_target = 0.9

# Query Planner
random_page_cost = 1.1          # For SSD
effective_io_concurrency = 200  # For SSD
```

**Restart PostgreSQL after changes:**

```powershell
# Windows
Restart-Service postgresql-x64-16

# Linux
sudo systemctl restart postgresql
```

---

## 🔐 Security Best Practices

### **1. Strong Passwords:**

```sql
-- Change user password
ALTER USER opex_user WITH PASSWORD 'NewStrongPassword123!';
```

### **2. Restrict Access:**

Edit `pg_hba.conf`:

```conf
# Local connections only
host    opex_db    opex_user    127.0.0.1/32    scram-sha-256

# For remote access (use with caution)
# host    opex_db    opex_user    192.168.1.0/24    scram-sha-256
```

### **3. Enable SSL (Production):**

```sql
-- Require SSL connections
ALTER USER opex_user WITH CONNECTION LIMIT 10;
```

### **4. Regular Backups:**

```powershell
# Automated backup script
pg_dump -U opex_user -d opex_db -F c -f "backup_$(Get-Date -Format 'yyyyMMdd').backup"
```

---

## 📊 Monitoring & Maintenance

### **Check Database Size:**

```sql
SELECT 
    pg_size_pretty(pg_database_size('opex_db')) as database_size;
```

### **Check Table Sizes:**

```sql
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### **Check Active Connections:**

```sql
SELECT 
    count(*) as active_connections,
    usename
FROM pg_stat_activity
WHERE datname = 'opex_db'
GROUP BY usename;
```

### **Vacuum Database (Weekly):**

```sql
VACUUM ANALYZE;
```

---

## 🔄 Backup & Restore

### **Backup:**

```powershell
# Full backup
pg_dump -U opex_user -d opex_db -F c -f opex_backup.backup

# SQL dump
pg_dump -U opex_user -d opex_db -f opex_backup.sql

# Compressed SQL dump
pg_dump -U opex_user -d opex_db | gzip > opex_backup.sql.gz
```

### **Restore:**

```powershell
# From custom format
pg_restore -U opex_user -d opex_db -c opex_backup.backup

# From SQL dump
psql -U opex_user -d opex_db -f opex_backup.sql

# From compressed SQL
gunzip -c opex_backup.sql.gz | psql -U opex_user -d opex_db
```

---

## 🚨 Troubleshooting

### **Issue: Connection Refused**

```powershell
# Check if PostgreSQL is running
Get-Service postgresql-x64-16

# Start if stopped
Start-Service postgresql-x64-16
```

### **Issue: Authentication Failed**

```sql
-- Reset password
psql -U postgres
ALTER USER opex_user WITH PASSWORD 'NewPassword';
\q
```

### **Issue: Permission Denied**

```sql
-- Grant all permissions
psql -U postgres -d opex_db
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO opex_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO opex_user;
\q
```

### **Issue: Port Already in Use**

```powershell
# Find process using port 5432
netstat -ano | findstr :5432

# Kill process (replace PID)
taskkill /PID <PID> /F
```

---

## 🔙 Rollback to SQLite

If you need to rollback:

```powershell
# 1. Stop application
# Press Ctrl+C

# 2. Update .env
# Change DATABASE_URL back to:
# DATABASE_URL=sqlite:///./opex.db

# 3. Restore SQLite backup
Copy-Item backend\opex_backup_*.db backend\opex.db -Force

# 4. Restart application
npm run dev
```

---

## 📚 Additional Resources

- **PostgreSQL Documentation:** https://www.postgresql.org/docs/
- **pgAdmin Documentation:** https://www.pgadmin.org/docs/
- **SQLAlchemy PostgreSQL:** https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
- **psycopg2 Documentation:** https://www.psycopg.org/docs/

---

## ✅ Success Checklist

- [ ] PostgreSQL installed and running
- [ ] Database and user created
- [ ] Python driver installed
- [ ] .env configured
- [ ] Migration completed successfully
- [ ] All tests passed
- [ ] Application running
- [ ] All features working
- [ ] Backup created
- [ ] Documentation reviewed

---

**Congratulations! Your OPEX Manager is now running on PostgreSQL!** 🎉
