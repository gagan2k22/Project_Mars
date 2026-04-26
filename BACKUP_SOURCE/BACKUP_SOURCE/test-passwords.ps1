# Test multiple password variations
$env:Path += ";C:\Program Files\PostgreSQL\16\bin"

$passwords = @(
    "support123",
    "password123",
    "password1234",
    "admin123",
    "postgres",
    "root",
    ""
)

Write-Host "🔍 Testing PostgreSQL passwords..." -ForegroundColor Cyan
Write-Host ""

foreach ($pwd in $passwords) {
    $env:PGPASSWORD = $pwd
    $displayPwd = if ($pwd -eq "") { "(empty)" } else { $pwd }
    Write-Host "Testing: $displayPwd" -ForegroundColor Yellow -NoNewline
    
    $result = psql -U postgres -h 127.0.0.1 -p 5432 -c "SELECT 1;" 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host " ✅ SUCCESS!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🎉 Correct password found: $displayPwd" -ForegroundColor Green
        $env:PGPASSWORD = $pwd
        
        # Now create the database
        Write-Host ""
        Write-Host "Creating database..." -ForegroundColor Cyan
        
        $sql = "CREATE DATABASE opex_manager; CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!'; ALTER ROLE opex_user SET client_encoding TO 'utf8'; ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed'; ALTER ROLE opex_user SET timezone TO 'UTC'; GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;"
        
        echo $sql | psql -U postgres -h 127.0.0.1 -p 5432
        
        if ($LASTEXITCODE -eq 0) {
            # Grant schema privileges
            $grantSql = "GRANT ALL ON SCHEMA public TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;"
            echo $grantSql | psql -U postgres -h 127.0.0.1 -p 5432 -d opex_manager
            
            Write-Host ""
            Write-Host "✅ Database created successfully!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Connection String:" -ForegroundColor Cyan
            Write-Host "postgresql://opex_user:OpexSecure2026!@localhost:5432/opex_manager" -ForegroundColor Yellow
        }
        
        $env:PGPASSWORD = ""
        exit 0
    }
    else {
        Write-Host " ❌" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "❌ None of the passwords worked!" -ForegroundColor Red
Write-Host ""
Write-Host "Please use pgAdmin 4 to create the database manually." -ForegroundColor Yellow
$env:PGPASSWORD = ""
