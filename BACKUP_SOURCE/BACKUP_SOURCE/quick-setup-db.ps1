# Quick PostgreSQL Database Setup
# Password: password123

$env:Path += ";C:\Program Files\PostgreSQL\16\bin"
$env:PGPASSWORD = "password123"

Write-Host "🐘 Creating OPEX Manager Database..." -ForegroundColor Cyan
Write-Host ""

# Create database and user
$sql = @"
CREATE DATABASE opex_manager;
CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!';
ALTER ROLE opex_user SET client_encoding TO 'utf8';
ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE opex_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;
"@

Write-Host "1️⃣ Creating database and user..." -ForegroundColor Yellow
echo $sql | psql -U postgres -h localhost -p 5432

if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Database created!" -ForegroundColor Green
    
    # Grant schema privileges
    Write-Host ""
    Write-Host "2️⃣ Granting schema privileges..." -ForegroundColor Yellow
    $grantSql = "GRANT ALL ON SCHEMA public TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;"
    echo $grantSql | psql -U postgres -h localhost -p 5432 -d opex_manager
    
    Write-Host "   ✅ Privileges granted!" -ForegroundColor Green
    Write-Host ""
    Write-Host "🎉 Database Setup Complete!" -ForegroundColor Green
    Write-Host ""
    Write-Host "📊 Connection Details:" -ForegroundColor Cyan
    Write-Host "   Database: opex_manager" -ForegroundColor White
    Write-Host "   User: opex_user" -ForegroundColor White
    Write-Host "   Password: OpexSecure2026!" -ForegroundColor White
    Write-Host "   Host: localhost" -ForegroundColor White
    Write-Host "   Port: 5432" -ForegroundColor White
    Write-Host ""
    Write-Host "🔗 Connection String:" -ForegroundColor Cyan
    Write-Host "   postgresql://opex_user:OpexSecure2026!@localhost:5432/opex_manager" -ForegroundColor Yellow
}
else {
    Write-Host "   ❌ Failed!" -ForegroundColor Red
    exit 1
}

$env:PGPASSWORD = ""
