# OPEX Manager - Master Restructuring Script
# Highly Dangerous - Ensure Backup exists!

Write-Host "`n"
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Yellow
Write-Host "║         OPEX MANAGER - PROJECT RESTRUCTURING                     ║" -ForegroundColor Yellow
Write-Host "║              Super Computer Mode 🚀                              ║" -ForegroundColor Yellow
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Yellow
Write-Host "`n"

$confirm = Read-Host "Have you created a manual backup or are you ready to proceed? (Y/N)"
if ($confirm -ne 'Y' -and $confirm -ne 'y') {
    Write-Host "❌ Operation aborted. Please create a backup first." -ForegroundColor Red
    exit 1
}

# Step 1: Backup
Write-Host " Step 1: Creating Safety Backup..." -ForegroundColor Yellow
.\scripts\backup-project.ps1

# Step 2: Restructure Directories
Write-Host "`n📁 Step 2: Restructuring Directories..." -ForegroundColor Yellow
python .\scripts\restructure-project.py

# Step 3: Update Imports
Write-Host "`n🔄 Step 3: Updating Import Statements..." -ForegroundColor Yellow
python .\scripts\update-imports.py

# Step 4: Final Verification Hints
Write-Host "`n" -NoNewline
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                    ✅ RESTRUCTURING COMPLETE                    ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host "`n"

Write-Host "📋 Verification Checklist:" -ForegroundColor Cyan
Write-Host "   1. Check if 'backend/app/api/v1/endpoints' has routers" -ForegroundColor White
Write-Host "   2. Check if 'backend/app/core' has database.py, config.py, etc." -ForegroundColor White
Write-Host "   3. Try running the backend: cd backend; python -m uvicorn app.main:app" -ForegroundColor White
Write-Host "   4. Check if root directory is clean" -ForegroundColor White
Write-Host "`n"

Write-Host "✨ Professional Structure Activated!" -ForegroundColor Green
