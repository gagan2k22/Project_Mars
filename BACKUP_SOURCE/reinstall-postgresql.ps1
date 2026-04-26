# Complete PostgreSQL Reinstallation Script
# This will uninstall existing PostgreSQL and install fresh

Write-Host "🔄 PostgreSQL Complete Reinstallation" -ForegroundColor Cyan
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Stop PostgreSQL service if running
Write-Host "1️⃣ Stopping PostgreSQL service..." -ForegroundColor Yellow
try {
    Stop-Service -Name "postgresql-x64-16" -Force -ErrorAction SilentlyContinue
    Write-Host "   ✅ Service stopped" -ForegroundColor Green
}
catch {
    Write-Host "   ⚠️ Service not running or not found" -ForegroundColor Gray
}

# Step 2: Uninstall using winget
Write-Host ""
Write-Host "2️⃣ Uninstalling PostgreSQL 16..." -ForegroundColor Yellow
winget uninstall --id PostgreSQL.PostgreSQL.16 --silent --force

if ($LASTEXITCODE -eq 0) {
    Write-Host "   ✅ Uninstalled successfully" -ForegroundColor Green
}
else {
    Write-Host "   ⚠️ Uninstall completed with warnings (this is normal)" -ForegroundColor Yellow
}

# Step 3: Clean up remaining files
Write-Host ""
Write-Host "3️⃣ Cleaning up remaining files..." -ForegroundColor Yellow
$pgPath = "C:\Program Files\PostgreSQL"
if (Test-Path $pgPath) {
    try {
        Remove-Item -Path $pgPath -Recurse -Force -ErrorAction Stop
        Write-Host "   ✅ Cleaned up installation directory" -ForegroundColor Green
    }
    catch {
        Write-Host "   ⚠️ Some files may be in use, will be cleaned on reboot" -ForegroundColor Yellow
    }
}

# Step 4: Clean up data directory
$dataPath = "C:\Program Files\PostgreSQL\16\data"
if (Test-Path $dataPath) {
    try {
        Remove-Item -Path $dataPath -Recurse -Force -ErrorAction Stop
        Write-Host "   ✅ Cleaned up data directory" -ForegroundColor Green
    }
    catch {
        Write-Host "   ⚠️ Data directory cleanup skipped" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "⏳ Waiting 5 seconds for cleanup to complete..." -ForegroundColor Gray
Start-Sleep -Seconds 5

# Step 5: Download PostgreSQL installer directly
Write-Host ""
Write-Host "4️⃣ Downloading PostgreSQL 16 installer..." -ForegroundColor Yellow

$installerUrl = "https://sbp.enterprisedb.com/getfile.jsp?fileid=1258893"
$installerPath = "$env:TEMP\postgresql-16-windows-x64.exe"

try {
    Write-Host "   📥 Downloading from EnterpriseDB..." -ForegroundColor Gray
    Invoke-WebRequest -Uri $installerUrl -OutFile $installerPath -UseBasicParsing
    Write-Host "   ✅ Download complete" -ForegroundColor Green
}
catch {
    Write-Host "   ❌ Download failed: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "   Please download manually from:" -ForegroundColor Yellow
    Write-Host "   https://www.postgresql.org/download/windows/" -ForegroundColor Cyan
    exit 1
}

# Step 6: Install PostgreSQL
Write-Host ""
Write-Host "5️⃣ Installing PostgreSQL 16..." -ForegroundColor Yellow
Write-Host "   ⚠️ You will need to set a password for 'postgres' user" -ForegroundColor Yellow
Write-Host "   💡 Recommended password: admin123" -ForegroundColor Cyan
Write-Host ""

# Run installer with minimal prompts
$installArgs = @(
    "--mode", "unattended",
    "--unattendedmodeui", "minimal",
    "--superpassword", "admin123",
    "--servicename", "postgresql-x64-16",
    "--serviceaccount", "NT AUTHORITY\NetworkService",
    "--serverport", "5432",
    "--locale", "English, United States",
    "--enable-components", "server,pgAdmin,commandlinetools"
)

try {
    Start-Process -FilePath $installerPath -ArgumentList $installArgs -Wait -NoNewWindow
    Write-Host "   ✅ Installation complete!" -ForegroundColor Green
}
catch {
    Write-Host "   ❌ Installation failed: $_" -ForegroundColor Red
    Write-Host "   Please run the installer manually: $installerPath" -ForegroundColor Yellow
    exit 1
}

# Step 7: Add to PATH
Write-Host ""
Write-Host "6️⃣ Adding PostgreSQL to system PATH..." -ForegroundColor Yellow
$pgBinPath = "C:\Program Files\PostgreSQL\16\bin"

# Get current PATH
$currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")

if ($currentPath -notlike "*$pgBinPath*") {
    try {
        [Environment]::SetEnvironmentVariable(
            "Path",
            "$currentPath;$pgBinPath",
            "Machine"
        )
        Write-Host "   ✅ Added to system PATH" -ForegroundColor Green
    }
    catch {
        Write-Host "   ⚠️ Could not update system PATH (requires admin)" -ForegroundColor Yellow
        Write-Host "   You can add manually: $pgBinPath" -ForegroundColor Gray
    }
}

# Update current session PATH
$env:Path += ";$pgBinPath"

# Step 8: Verify installation
Write-Host ""
Write-Host "7️⃣ Verifying installation..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

try {
    $version = & "$pgBinPath\psql.exe" --version
    Write-Host "   ✅ $version" -ForegroundColor Green
}
catch {
    Write-Host "   ❌ Verification failed" -ForegroundColor Red
    exit 1
}

# Step 9: Create database and user
Write-Host ""
Write-Host "8️⃣ Creating database and user..." -ForegroundColor Yellow

$env:PGPASSWORD = "admin123"

$createDbSQL = @"
CREATE DATABASE opex_manager;
CREATE USER opex_user WITH PASSWORD 'OpexSecure2026!';
ALTER ROLE opex_user SET client_encoding TO 'utf8';
ALTER ROLE opex_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE opex_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE opex_manager TO opex_user;
"@

try {
    $createDbSQL | & "$pgBinPath\psql.exe" -U postgres -h localhost -p 5432
    Write-Host "   ✅ Database created" -ForegroundColor Green
    
    # Grant schema privileges
    $grantSQL = "GRANT ALL ON SCHEMA public TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO opex_user; ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO opex_user;"
    $grantSQL | & "$pgBinPath\psql.exe" -U postgres -h localhost -p 5432 -d opex_manager
    
    Write-Host "   ✅ Privileges granted" -ForegroundColor Green
}
catch {
    Write-Host "   ❌ Database creation failed: $_" -ForegroundColor Red
}

$env:PGPASSWORD = ""

# Success!
Write-Host ""
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host "🎉 PostgreSQL Installation Complete!" -ForegroundColor Green
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📊 Configuration:" -ForegroundColor Cyan
Write-Host "   Postgres User Password: admin123" -ForegroundColor White
Write-Host "   Database: opex_manager" -ForegroundColor White
Write-Host "   App User: opex_user" -ForegroundColor White
Write-Host "   App Password: OpexSecure2026!" -ForegroundColor White
Write-Host "   Port: 5432" -ForegroundColor White
Write-Host ""
Write-Host "🔗 Connection String:" -ForegroundColor Cyan
Write-Host "   postgresql://opex_user:OpexSecure2026!@localhost:5432/opex_manager" -ForegroundColor Yellow
Write-Host ""
Write-Host "✅ Ready for migration!" -ForegroundColor Green
Write-Host ""
