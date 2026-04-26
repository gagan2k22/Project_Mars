# Portable PostgreSQL Setup Script
# This downloads and configures PostgreSQL without system installation

Write-Host "🐘 Setting up Portable PostgreSQL..." -ForegroundColor Cyan

$pgVersion = "16.1-1"
$pgDir = "$PSScriptRoot\postgresql-portable"
$pgUrl = "https://get.enterprisedb.com/postgresql/postgresql-$pgVersion-windows-x64-binaries.zip"

# Create directory
New-Item -ItemType Directory -Force -Path $pgDir | Out-Null

Write-Host "📥 Downloading PostgreSQL binaries..." -ForegroundColor Yellow
Write-Host "   URL: $pgUrl" -ForegroundColor Gray

try {
    $zipFile = "$pgDir\postgresql.zip"
    Invoke-WebRequest -Uri $pgUrl -OutFile $zipFile -UseBasicParsing
    
    Write-Host "📦 Extracting..." -ForegroundColor Yellow
    Expand-Archive -Path $zipFile -DestinationPath $pgDir -Force
    Remove-Item $zipFile
    
    Write-Host "⚙️ Initializing database..." -ForegroundColor Yellow
    $dataDir = "$pgDir\data"
    & "$pgDir\pgsql\bin\initdb.exe" -D $dataDir -U postgres -A trust
    
    Write-Host "🚀 Starting PostgreSQL..." -ForegroundColor Yellow
    & "$pgDir\pgsql\bin\pg_ctl.exe" -D $dataDir -l "$pgDir\logfile.log" start
    
    Start-Sleep -Seconds 3
    
    Write-Host "✅ PostgreSQL is running!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Connection details:" -ForegroundColor Cyan
    Write-Host "  Host: localhost" -ForegroundColor White
    Write-Host "  Port: 5432" -ForegroundColor White
    Write-Host "  User: postgres" -ForegroundColor White
    Write-Host "  Password: (none - trust authentication)" -ForegroundColor White
    Write-Host ""
    Write-Host "To stop: .\postgresql-portable\pgsql\bin\pg_ctl.exe -D .\postgresql-portable\data stop" -ForegroundColor Yellow
    
}
catch {
    Write-Host "❌ Error: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please download PostgreSQL manually from:" -ForegroundColor Yellow
    Write-Host "https://www.postgresql.org/download/windows/" -ForegroundColor Cyan
}
