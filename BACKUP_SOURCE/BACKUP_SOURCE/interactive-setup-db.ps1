# Interactive PostgreSQL Database Setup
# This will prompt you for the postgres password

$env:Path += ";C:\Program Files\PostgreSQL\16\bin"

Write-Host "🐘 PostgreSQL Database Setup" -ForegroundColor Cyan
Write-Host "=============================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please enter your postgres password when prompted" -ForegroundColor Yellow
Write-Host ""

# Create SQL file
$sqlFile = "setup-opex-db.sql"
$sqlContent = @"
CREATE DATABASE opex_manager;
CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!';
ALTER ROLE opex_user SET client_encoding TO 'utf8';
ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE opex_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;
\c opex_manager
GRANT ALL ON SCHEMA public TO opex_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;
"@

Set-Content -Path $sqlFile -Value $sqlContent

Write-Host "Running SQL setup..." -ForegroundColor Yellow
Write-Host ""

# Run with interactive password prompt
psql -U postgres -h 127.0.0.1 -p 5432 -f $sqlFile

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Database setup complete!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Connection String:" -ForegroundColor Cyan
    Write-Host "postgresql://opex_user:OpexSecure2026!@localhost:5432/opex_manager" -ForegroundColor Yellow
}
else {
    Write-Host ""
    Write-Host "❌ Setup failed. Please check your password." -ForegroundColor Red
}

Remove-Item $sqlFile -ErrorAction SilentlyContinue
