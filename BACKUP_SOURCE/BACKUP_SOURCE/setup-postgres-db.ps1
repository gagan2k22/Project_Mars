# PostgreSQL Database Setup Script for Windows
# This creates the database and user for OPEX Manager

Write-Host "🐘 Setting up PostgreSQL Database..." -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Add PostgreSQL to PATH for this session
$env:Path += ";C:\Program Files\PostgreSQL\16\bin"

Write-Host "📝 Please enter your PostgreSQL 'postgres' user password" -ForegroundColor Yellow
Write-Host "   (This is the password you set during PostgreSQL installation)" -ForegroundColor Gray
Write-Host ""

# Prompt for password
$pgPassword = Read-Host "Enter postgres password"
$env:PGPASSWORD = $pgPassword

Write-Host ""
Write-Host "🔧 Creating database and user..." -ForegroundColor Yellow

# Create database and user
$sqlCommands = "CREATE DATABASE opex_manager; CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!'; ALTER ROLE opex_user SET client_encoding TO 'utf8'; ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed'; ALTER ROLE opex_user SET timezone TO 'UTC'; GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;"

# Execute SQL
echo $sqlCommands | psql -U postgres -h localhost -p 5432

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Database created successfully!" -ForegroundColor Green
    
    # Grant schema privileges
    Write-Host ""
    Write-Host "🔧 Setting up schema privileges..." -ForegroundColor Yellow
    
    $schemaSQL = "GRANT ALL ON SCHEMA public TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;"
    
    echo $schemaSQL | psql -U postgres -h localhost -p 5432 -d opex_manager
    
    Write-Host "✅ Schema privileges configured!" -ForegroundColor Green
    Write-Host ""
    Write-Host "======================================" -ForegroundColor Cyan
    Write-Host "🎉 PostgreSQL Setup Complete!" -ForegroundColor Green
    Write-Host "======================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "📊 Database Details:" -ForegroundColor Cyan
    Write-Host "   Database: opex_manager" -ForegroundColor White
    Write-Host "   User: opex_user" -ForegroundColor White
    Write-Host "   Password: OpexSecure2026!" -ForegroundColor White
    Write-Host "   Host: localhost" -ForegroundColor White
    Write-Host "   Port: 5432" -ForegroundColor White
    Write-Host ""
    Write-Host "🔗 Connection String:" -ForegroundColor Cyan
    Write-Host "   postgresql://opex_user:OpexSecure2026!@localhost:5432/opex_manager" -ForegroundColor Yellow
    Write-Host ""
}
else {
    Write-Host "❌ Database creation failed!" -ForegroundColor Red
    Write-Host "   Please check your postgres password and try again" -ForegroundColor Red
    exit 1
}

# Clear password from environment
$env:PGPASSWORD = ""
