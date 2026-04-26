# OPEX Manager Backup Script
# Creates a complete backup of the application

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupName = "OPEX_MANAGER_BACKUP_$timestamp"
$sourcePath = "."
$backupPath = "..\$backupName"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "OPEX Manager Application Backup" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Backup Name: $backupName" -ForegroundColor Yellow
Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n" -ForegroundColor Yellow

# Create backup directory
Write-Host "Creating backup directory..." -ForegroundColor Green
New-Item -ItemType Directory -Path $backupPath -Force | Out-Null

# Copy files using robocopy (excluding large/unnecessary directories)
Write-Host "Copying application files..." -ForegroundColor Green
robocopy $sourcePath $backupPath /E `
    /XD node_modules .venv dist build __pycache__ .pytest_cache .git .gemini `
    /XF *.log *.pyc *.db-shm *.db-wal `
    /NFL /NDL /NJH /NJS /nc /ns /np

Write-Host "`nBackup directory created at: $backupPath" -ForegroundColor Green

# Compress the backup
Write-Host "`nCompressing backup..." -ForegroundColor Green
$zipPath = "$backupPath.zip"
Compress-Archive -Path "$backupPath\*" -DestinationPath $zipPath -Force

# Get backup size
$size = (Get-Item $zipPath).Length / 1MB
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Backup Completed Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Backup file: $zipPath" -ForegroundColor Yellow
Write-Host "Backup size: $([math]::Round($size, 2)) MB" -ForegroundColor Yellow
Write-Host "`nBackup includes:" -ForegroundColor White
Write-Host "  - Source code (frontend & backend)" -ForegroundColor White
Write-Host "  - Configuration files" -ForegroundColor White
Write-Host "  - Database schema" -ForegroundColor White
Write-Host "  - Documentation" -ForegroundColor White
Write-Host "  - Test scripts" -ForegroundColor White
Write-Host "`n========================================`n" -ForegroundColor Cyan
