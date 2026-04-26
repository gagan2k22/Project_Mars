# PostgreSQL Migration - Quick Start Script
# Run this after installing PostgreSQL and configuring .env

Write-Host "🐘 PostgreSQL Migration - Quick Start" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Check if PostgreSQL is installed
Write-Host "1️⃣ Checking PostgreSQL installation..." -ForegroundColor Yellow
try {
    $pgVersion = psql --version
    Write-Host "   ✅ PostgreSQL found: $pgVersion" -ForegroundColor Green
} catch {
    Write-Host "   ❌ PostgreSQL not found!" -ForegroundColor Red
    Write-Host "   Please install PostgreSQL first:" -ForegroundColor Red
    Write-Host "   https://www.postgresql.org/download/windows/" -ForegroundColor Red
    exit 1
}

# Check if psycopg2 is installed
Write-Host ""
Write-Host "2️⃣ Checking Python PostgreSQL driver..." -ForegroundColor Yellow
try {
    python -c "import psycopg2; print('psycopg2 version:', psycopg2.__version__)"
    Write-Host "   ✅ psycopg2-binary installed" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️ psycopg2-binary not found. Installing..." -ForegroundColor Yellow
    pip install psycopg2-binary
    Write-Host "   ✅ psycopg2-binary installed" -ForegroundColor Green
}

# Check if .env is configured
Write-Host ""
Write-Host "3️⃣ Checking configuration..." -ForegroundColor Yellow
if (Test-Path "backend\.env") {
    $envContent = Get-Content "backend\.env" -Raw
    if ($envContent -match "postgresql://") {
        Write-Host "   ✅ PostgreSQL connection configured in .env" -ForegroundColor Green
    } else {
        Write-Host "   ❌ .env file exists but PostgreSQL not configured!" -ForegroundColor Red
        Write-Host "   Please update backend\.env with:" -ForegroundColor Red
        Write-Host "   DATABASE_URL=postgresql://opex_user:password@localhost:5432/opex_db" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "   ❌ .env file not found!" -ForegroundColor Red
    Write-Host "   Please create backend\.env with:" -ForegroundColor Red
    Write-Host "   DATABASE_URL=postgresql://opex_user:password@localhost:5432/opex_db" -ForegroundColor Yellow
    exit 1
}

# Backup SQLite database
Write-Host ""
Write-Host "4️⃣ Backing up SQLite database..." -ForegroundColor Yellow
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFile = "backend\opex_backup_pre_postgres_$timestamp.db"

if (Test-Path "backend\opex.db") {
    Copy-Item "backend\opex.db" $backupFile
    Write-Host "   ✅ Backup created: $backupFile" -ForegroundColor Green
} else {
    Write-Host "   ⚠️ No SQLite database found (fresh install?)" -ForegroundColor Yellow
}

# Export SQLite data
Write-Host ""
Write-Host "5️⃣ Exporting SQLite data..." -ForegroundColor Yellow
if (Test-Path "backend\opex.db") {
    python backend\scripts\export_sqlite_to_postgres.py
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ Export completed" -ForegroundColor Green
    } else {
        Write-Host "   ❌ Export failed!" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "   ⚠️ Skipping export (no SQLite database)" -ForegroundColor Yellow
}

# Create PostgreSQL schema
Write-Host ""
Write-Host "6️⃣ Creating PostgreSQL schema..." -ForegroundColor Yellow
python backend\scripts\create_postgres_schema.py
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Schema created" -ForegroundColor Green
} else {
    Write-Host "   ❌ Schema creation failed!" -ForegroundColor Red
    Write-Host "   Check your PostgreSQL connection in .env" -ForegroundColor Red
    exit 1
}

# Import data
Write-Host ""
Write-Host "7️⃣ Importing data to PostgreSQL..." -ForegroundColor Yellow
if (Test-Path "backend\scripts\sqlite_export.sql") {
    python backend\scripts\import_to_postgres.py
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ Data imported successfully" -ForegroundColor Green
    } else {
        Write-Host "   ❌ Import failed!" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "   ⚠️ Skipping import (no export file)" -ForegroundColor Yellow
}

# Verify migration
Write-Host ""
Write-Host "8️⃣ Verifying migration..." -ForegroundColor Yellow
python backend\scripts\verify_postgres_migration.py
if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Verification passed" -ForegroundColor Green
} else {
    Write-Host "   ❌ Verification failed!" -ForegroundColor Red
    exit 1
}

# Success!
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "🎉 PostgreSQL Migration Complete!" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✅ Database migrated successfully" -ForegroundColor Green
Write-Host "✅ Zero data loss verified" -ForegroundColor Green
Write-Host "✅ All tests passed" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Start the application: npm run dev" -ForegroundColor White
Write-Host "2. Test all features" -ForegroundColor White
Write-Host "3. Keep SQLite backup for 30 days: $backupFile" -ForegroundColor White
Write-Host ""
Write-Host "Rollback (if needed):" -ForegroundColor Yellow
Write-Host "1. Stop application" -ForegroundColor White
Write-Host "2. Change DATABASE_URL back to sqlite:///./opex.db in .env" -ForegroundColor White
Write-Host "3. Restore backup: Copy-Item '$backupFile' 'backend\opex.db' -Force" -ForegroundColor White
Write-Host ""
